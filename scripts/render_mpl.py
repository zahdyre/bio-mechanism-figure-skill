#!/usr/bin/env python3
"""Fallback PNG/PDF renderer: draws the same scene.json with matplotlib.

Used by export_previews.py when no SVG rasterizer (cairosvg / rsvg-convert /
headless chromium) is available, so PNG and PDF still exist and still match
the scene content. Matplotlib rendering is a preview approximation of the
SVG geometry; the SVG remains the editable source of truth.

Usage: python3 render_mpl.py scene.json out.png [out.pdf]
"""
import json
import sys

SCHEMA = "biological-mechanism-scene/v1"

KIND_SHAPE = {
    "protein": "round", "gene": "square", "complex": "hexagon",
    "small_molecule": "circle", "cell": "round", "organelle": "ellipse",
    "process": "diamond", "unknown": "round",
}
MARKER_STYLE = {
    "activation": "-|>", "inhibition": "-[", "phosphorylation": "-|>",
    "dephosphorylation": "-|>", "ubiquitination": "-|>", "degradation": "-|>",
    "binding": "-", "recruitment": "-|>", "transport": "-|>",
    "conversion": "-|>", "neutral": "-|>", "unknown": "-",
}


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: python3 render_mpl.py scene.json out.png [out.pdf]")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import (FancyBboxPatch, Circle, Ellipse,
                                        RegularPolygon, FancyArrowPatch)
        import matplotlib.patheffects as pe
    except ImportError as exc:
        raise SystemExit("matplotlib not available: %s" % exc)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        scene = json.load(f)
    if scene.get("schema_version") != SCHEMA:
        raise SystemExit("unexpected scene schema_version %r"
                         % scene.get("schema_version"))
    w, h = scene["canvas"]["width_px"], scene["canvas"]["height_px"]
    dpi = float(scene.get("canvas", {}).get("dpi", 200))
    fig = plt.figure(figsize=(w / 100.0, h / 100.0), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.invert_yaxis()
    ax.axis("off")
    ax.set_title(scene.get("title", ""), fontsize=14, loc="left", pad=20)

    # compartments
    for c in scene.get("compartments", []):
        ax.add_patch(plt.Rectangle((c["x"], c["y"]), c.get("w", 100), c.get("h", 100),
                                   fill=False, edgecolor="#8A93A6", linestyle="--",
                                   linewidth=1.4))
        ax.text(c["x"] + 6, c["y"] + 10, c.get("label", ""), fontsize=9,
                color="#5A6478", va="top")

    entities = {}
    for e in scene.get("entities", []):
        eid = e.get("id")
        entities[eid] = e
        kind = e.get("kind", "unknown")
        shape = KIND_SHAPE.get(kind, "round")
        x, y = float(e.get("x", 0)), float(e.get("y", 0))
        wpx = float(e.get("w", 150))
        hpx = float(e.get("h", 56))
        fc = e.get("fill", "#F2F7FC")
        ec = e.get("stroke", "#333333")
        if shape == "round":
            ax.add_patch(FancyBboxPatch((x - wpx / 2, y - hpx / 2), wpx, hpx,
                                        boxstyle="round,pad=0,rounding_size=8",
                                        facecolor=fc, edgecolor=ec, linewidth=1.2))
        elif shape == "square":
            ax.add_patch(plt.Rectangle((x - wpx / 2, y - hpx / 2), wpx, hpx,
                                       facecolor=fc, edgecolor=ec, linewidth=1.2))
        elif shape == "circle":
            ax.add_patch(Circle((x, y), min(wpx, hpx) / 2.0, facecolor=fc,
                                edgecolor=ec, linewidth=1.2))
        elif shape == "ellipse":
            ax.add_patch(Ellipse((x, y), wpx, hpx, facecolor=fc, edgecolor=ec,
                                 linewidth=1.2))
        elif shape == "hexagon":
            ax.add_patch(RegularPolygon((x, y), 6, radius=max(wpx, hpx) / 2.0,
                                        orientation=0.5, facecolor=fc,
                                        edgecolor=ec, linewidth=1.2))
        elif shape == "diamond":
            ax.add_patch(RegularPolygon((x, y), 4, radius=max(wpx, hpx) / 2.0,
                                        orientation=0.25, facecolor=fc,
                                        edgecolor=ec, linewidth=1.2))
        style = "italic" if e.get("label_style") == "italic" else "normal"
        ax.text(x, y, e.get("display", eid), ha="center", va="center",
                fontsize=10, style=style, wrap=True)

    # edges
    for e in scene.get("edges", []):
        f, t = entities.get(e.get("from")), entities.get(e.get("to"))
        if f is None or t is None:
            continue
        kind = e.get("kind", "unknown")
        arrow = MARKER_STYLE.get(kind, "-|>")
        color = e.get("color", "#1A1A1A")
        ls = {"solid": "-", "dashed": "--", "dotted": ":"}.get(e.get("style"), "-")
        ax.add_patch(FancyArrowPatch((f["x"], f["y"]), (t["x"], t["y"]),
                                     arrowstyle=arrow, mutation_scale=14,
                                     color=color, linestyle=ls, linewidth=1.6,
                                     shrinkA=24, shrinkB=24))
        label = e.get("label")
        if label:
            mx, my = (f["x"] + t["x"]) / 2.0, (f["y"] + t["y"]) / 2.0
            ax.text(mx, my, label, ha="center", va="bottom", fontsize=8,
                    color=color, path_effects=[pe.withStroke(linewidth=2.5,
                                                             foreground="white")])

    # legend (top-right, from scene legend entries)
    if scene.get("legend"):
        handles = []
        labels = []
        for lg in scene["legend"]:
            color = (lg.get("colors") or ["#1A1A1A"])[0]
            sym = lg.get("symbol", "node")
            if sym in ("arrow", "tbar", "circle", "line"):
                handles.append(plt.Line2D([0], [0], color=color, linewidth=2))
            else:
                handles.append(plt.Rectangle((0, 0), 1, 1, fc=color, ec="#666"))
            labels.append(lg.get("item", ""))
        if handles:
            ax.legend(handles, labels, loc="upper right", fontsize=8,
                      framealpha=0.95)

    # chart block (bar/line/scatter from scene.chart), drawn in axis coords
    chart = scene.get("chart")
    if chart:
        series = chart.get("series", [])
        xvals = chart["x"]["values"]
        kind = chart.get("kind", "bar")
        n = len(xvals)
        xoff, yoff, cw_, chh = w * 0.08, h * 0.14, w * 0.84, h * 0.70
        yvals = [v for s in series for v in s.get("values", [])]
        ymax = max(yvals) * 1.15 if yvals else 1.0
        ymin = min([0.0] + yvals) if yvals else 0.0
        if ymin == 0.0 and any(v < 0 for v in yvals):
            ymin = min(yvals) * 1.15

        def yp(v):
            return yoff + chh - (v - ymin) / (ymax - ymin) * chh

        def xp(i):
            return xoff + (i + 0.5) * cw_ / n

        ax.add_patch(plt.Rectangle((xoff, yoff), cw_, chh, fill=False,
                                   edgecolor="#555", linewidth=1.2))
        for k in range(6):
            v = ymin + (ymax - ymin) * k / 5.0
            ax.plot([xoff - 4, xoff], [yp(v), yp(v)], color="#999", linewidth=1)
            ax.text(xoff - 8, yp(v), "%.3g" % v, ha="right", va="center", fontsize=7)
        for i, xv in enumerate(xvals):
            ax.text(xp(i), yoff - 8, str(xv), ha="center", va="bottom", fontsize=8)
        ax.text(xoff + cw_ / 2, yoff - 26, chart["x"].get("label", ""),
                ha="center", fontsize=9)
        ax.text(xoff - 42, yoff + chh / 2, chart["y"].get("label", ""),
                rotation=90, ha="center", va="center", fontsize=9)
        bw = cw_ / n / (len(series) + 1)
        for si, s in enumerate(series):
            color = s.get("color", "#1F77B4")
            vals = s.get("values", [])
            errs = s.get("error") or []
            sig = s.get("significant") or []
            xshift = (si - (len(series) - 1) / 2.0) * bw
            for i, v in enumerate(vals):
                xx = xp(i) + xshift
                if kind == "bar":
                    y0 = yp(ymin if ymin < v else v) if v >= 0 else yp(v)
                    y1 = yp(0.0) if ymin <= 0 <= ymax else yp(ymin)
                    yb = min(y0, y1)
                    ax.add_patch(plt.Rectangle((xx - bw / 2, yb), bw, abs(y0 - y1),
                                               facecolor=color, edgecolor="#444",
                                               linewidth=0.6))
                else:
                    ax.plot(xx, yp(v), marker="o", markersize=4, color=color)
                if i < len(errs) and errs[i]:
                    ax.plot([xx, xx], [yp(v + errs[i]), yp(v - errs[i])],
                            color="#222", linewidth=1.2)
                if i < len(sig) and sig[i]:
                    top = yp(v + (errs[i] if i < len(errs) and errs[i] else 0))
                    ax.text(xx, top - 8, "*", ha="center", va="bottom", fontsize=10)
            if kind != "bar":
                xs = [xp(i) + xshift for i in range(len(vals))]
                ys = [yp(v) for v in vals]
                ax.plot(xs, ys, color=color, linewidth=2)
        # series legend at right of chart box
        ly = yoff
        for s in series:
            ax.add_patch(plt.Rectangle((xoff + cw_ + 12, ly), 12, 9,
                                       facecolor=s.get("color", "#1F77B4"),
                                       edgecolor="#555", linewidth=0.6))
            ax.text(xoff + cw_ + 30, ly + 4, s.get("label", s.get("id", "")),
                    fontsize=8, va="center")
            ly += 20

    if scene.get("note"):
        fig.text(0.02, 0.01, scene["note"], fontsize=7, color="#555555")

    out_png = sys.argv[2]
    fig.savefig(out_png, dpi=dpi, facecolor="white")
    print("wrote %s (dpi=%s)" % (out_png, dpi))
    if len(sys.argv) > 3:
        fig.savefig(sys.argv[3], facecolor="white")
        print("wrote %s" % sys.argv[3])


if __name__ == "__main__":
    main()
