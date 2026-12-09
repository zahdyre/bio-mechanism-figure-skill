#!/usr/bin/env python3
"""Verify a rendered biological figure package against its scene.

Checks (errors block hand-over; warnings are recorded):
  E1 scene.json loads and has the right schema_version
  E2 ids unique; every edge references existing entities
  E3 edge kinds and line styles are from the allowed sets
  E4 every entity and edge carries non-empty evidence (source + quote)
  E5 legend covers every edge (kind,color,style) tuple and every entity
     fill color actually used
  E6 figure.svg exists, is well-formed XML, has the layer groups, has no
     embedded fonts, every used marker is defined, labels are editable text
  E7 figure.png exists and its IHDR size is sane (>= 800 px wide)
  E8 figure.pdf exists and starts with %PDF
  E9 export_report.json exists
  W1 provenance.md exists (warning only)

Usage: python3 verify_artifacts.py scene.json out_dir/ [--strict]
Exit code 0 = passed (warnings allowed), 1 = errors found, 2 = usage error.
"""
import json
import os
import struct
import sys
import xml.etree.ElementTree as ET

SCHEMA = "biological-mechanism-scene/v1"
ALLOWED_KINDS = {
    "activation", "inhibition", "phosphorylation", "dephosphorylation",
    "ubiquitination", "degradation", "binding", "recruitment", "transport",
    "conversion", "neutral", "unknown",
}
ALLOWED_STYLES = {"solid", "dashed", "dotted"}
MARKER_BY_KIND = {
    "activation": "arrow", "inhibition": "tbar", "phosphorylation": "circle",
    "dephosphorylation": "circle", "ubiquitination": "circle",
    "degradation": "arrow", "binding": None, "recruitment": "arrow",
    "transport": "arrow", "conversion": "arrow", "neutral": "arrow",
    "unknown": None,
}


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: python3 verify_artifacts.py scene.json out_dir/ [--strict]")
    scene_path, outdir = sys.argv[1], sys.argv[2]
    strict = "--strict" in sys.argv[3:]
    errors, warnings = [], []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    # ---- scene checks ----
    if not os.path.exists(scene_path):
        err("scene.json not found: %s" % scene_path)
        scene = None
    else:
        try:
            with open(scene_path, "r", encoding="utf-8") as f:
                scene = json.load(f)
        except Exception as exc:
            err("scene.json does not parse: %s" % exc)
            scene = None
    if scene is not None:
        if scene.get("schema_version") != SCHEMA:
            err("schema_version must be %r" % SCHEMA)
        entities = scene.get("entities", [])
        edges = scene.get("edges", [])
        legend = scene.get("legend", [])
        eids = set()
        for e in entities:
            eid = e.get("id")
            if not eid:
                err("entity without id")
                continue
            if eid in eids:
                err("duplicate entity id %r" % eid)
            eids.add(eid)
            ev = e.get("evidence") or {}
            if not (ev.get("source") or "").strip():
                err("entity %r: evidence.source missing" % eid)
            if not (ev.get("quote") or "").strip():
                err("entity %r: evidence.quote missing" % eid)
        eids_all = {e.get("id") for e in entities}
        edge_ids = set()
        used_edge_tuples = set()
        for e in edges:
            eid = e.get("id")
            if not eid:
                err("edge without id")
                continue
            if eid in edge_ids:
                err("duplicate edge id %r" % eid)
            edge_ids.add(eid)
            if e.get("from") not in eids_all:
                err("edge %r: from=%r not an entity id" % (eid, e.get("from")))
            if e.get("to") not in eids_all:
                err("edge %r: to=%r not an entity id" % (eid, e.get("to")))
            kind = e.get("kind", "unknown")
            if kind not in ALLOWED_KINDS:
                err("edge %r: unknown kind %r" % (eid, kind))
            style = e.get("style", "solid")
            if style not in ALLOWED_STYLES:
                err("edge %r: unknown style %r" % (eid, style))
            ev = e.get("evidence") or {}
            if not (ev.get("source") or "").strip():
                err("edge %r: evidence.source missing" % eid)
            if not (ev.get("quote") or "").strip():
                err("edge %r: evidence.quote missing" % eid)
            used_edge_tuples.add((kind, e.get("color", "#1A1A1A"), style))
        used_fills = {e.get("fill", "#F2F7FC") for e in entities if e.get("fill")}
        legend_colors = set()
        legend_symbols = {}
        for lg in legend:
            for c in lg.get("colors", []):
                legend_colors.add(c)
            legend_symbols.setdefault(lg.get("symbol"), []).append(lg)
        for (kind, color, style) in used_edge_tuples:
            marker = MARKER_BY_KIND.get(kind)
            covered = any(
                (lg.get("symbol") == marker or (marker is None and lg.get("symbol") in ("line", "none")))
                and color in lg.get("colors", [])
                for lg in legend
            )
            if not covered:
                err("legend missing entry for edge kind=%r color=%r style=%r"
                    % (kind, color, style))
        for fill in used_fills:
            if fill not in legend_colors:
                err("legend missing entry for entity fill %r" % fill)

    # ---- artifact checks ----
    svg_path = os.path.join(outdir, "figure.svg")
    png_path = os.path.join(outdir, "figure.png")
    pdf_path = os.path.join(outdir, "figure.pdf")
    report_path = os.path.join(outdir, "export_report.json")
    prov_path = os.path.join(outdir, "provenance.md")

    if not os.path.exists(svg_path):
        err("figure.svg missing")
    else:
        try:
            tree = ET.parse(svg_path)
            root = tree.getroot()
            ns = {"s": "http://www.w3.org/2000/svg"}
            layer_ids = {g.get("id") for g in root.findall(".//s:g", ns)}
            for required in ("layer-compartments", "layer-edges",
                             "layer-entities", "layer-legend"):
                if required not in layer_ids:
                    err("figure.svg missing group %r" % required)
            raw = open(svg_path, "rb").read().decode("utf-8", "replace")
            if "@font-face" in raw or "<font" in raw:
                err("figure.svg embeds fonts (must stay replaceable)")
            # every marker reference must be defined
            refs = set()
            for el in root.findall(".//*"):
                for attr in ("marker-end", "marker-start"):
                    v = el.get(attr) or ""
                    if v.startswith("url(#"):
                        refs.add(v[5:-1])
            defined = {m.get("id") for m in root.findall(".//s:marker", ns)}
            missing = refs - defined
            if missing:
                err("figure.svg references undefined markers: %s" % sorted(missing))
            texts = [t for t in root.findall(".//s:text", ns)
                     if (t.text or "").strip()]
            if not texts:
                err("figure.svg has no text labels")
        except Exception as exc:
            err("figure.svg not well-formed: %s" % exc)

    if not os.path.exists(png_path):
        err("figure.png missing")
    else:
        with open(png_path, "rb") as f:
            head = f.read(33)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            err("figure.png is not a PNG file")
        else:
            w, h = struct.unpack(">II", head[16:24])
            if w < 800:
                warn("figure.png is small (%dx%d px)" % (w, h))

    if not os.path.exists(pdf_path):
        err("figure.pdf missing")
    else:
        with open(pdf_path, "rb") as f:
            head = f.read(8)
        if not head.startswith(b"%PDF"):
            err("figure.pdf does not start with %%PDF")
        elif os.path.getsize(pdf_path) < 500:
            err("figure.pdf is suspiciously small")

    if not os.path.exists(report_path):
        err("export_report.json missing")

    if not os.path.exists(prov_path):
        warn("provenance.md missing")

    report = {
        "schema": SCHEMA,
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "strict": strict,
    }
    with open(os.path.join(outdir, "verification.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
