#!/usr/bin/env python3
"""Render a biological-mechanism scene (scene.json) into a layered, editable SVG.

Usage: python3 render_svg.py scene.json out.svg

Design goals:
- deterministic output: same scene -> same SVG;
- layered groups with stable ids (layer-compartments, layer-edges,
  layer-entities, layer-labels, layer-legend, layer-title);
- semantic data-* attributes on every entity and edge;
- legend generated from the encodings actually used in the scene;
- no embedded fonts, text stays editable (<text> elements).
"""
import json
import math
import sys

SCHEMA = "biological-mechanism-scene/v1"

# edge kind -> marker name
MARKER = {
    "activation": "arrow",
    "inhibition": "tbar",
    "phosphorylation": "circle",
    "dephosphorylation": "circle",
    "ubiquitination": "circle",
    "degradation": "arrow",
    "binding": "none",
    "recruitment": "arrow",
    "transport": "arrow",
    "conversion": "arrow",
    "neutral": "arrow",
    "unknown": "none",
}
DEFAULT_EDGE_LABEL = {
    "activation": "activates",
    "inhibition": "inhibits",
    "phosphorylation": "P",
    "dephosphorylation": "de-P",
    "ubiquitination": "Ub",
    "degradation": "degrades",
    "binding": "binds",
    "recruitment": "recruits",
    "transport": "translocates",
    "conversion": "produces",
    "neutral": "regulates",
    "unknown": "?",
}
KIND_SHAPE = {
    "protein": "rounded_rect",
    "gene": "rect",
    "complex": "hexagon",
    "small_molecule": "circle",
    "cell": "rounded_rect",
    "organelle": "ellipse",
    "process": "diamond",
    "unknown": "rounded_rect",
}
ALLOWED_KINDS = set(MARKER)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def is_cjk(ch):
    return ord(ch) > 0x2E80


def text_w(segment, font):
    return sum((1.0 if is_cjk(c) else 0.58) * font for c in segment)


def wrap_text(text, width_px, font):
    words = str(text).split()
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial, font) <= width_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def load_scene(path):
    with open(path, "r", encoding="utf-8") as f:
        scene = json.load(f)
    if scene.get("schema_version") != SCHEMA:
        raise SystemExit("scene schema_version must be %r (got %r)"
                         % (SCHEMA, scene.get("schema_version")))
    scene.setdefault("canvas", {"width_px": 1600, "height_px": 1200})
    scene.setdefault("compartments", [])
    scene.setdefault("entities", [])
    scene.setdefault("edges", [])
    scene.setdefault("legend", [])
    scene.setdefault("chart", None)
    scene.setdefault("sources", [])
    return scene


def node_geo(e, entities):
    """Return (cx, cy, w, h, shape) for an entity."""
    kind = e.get("kind", "unknown")
    shape = e.get("shape") or KIND_SHAPE.get(kind, "rounded_rect")
    x = float(e.get("x", 0))
    y = float(e.get("y", 0))
    if shape == "circle":
        r = float(e.get("h") or e.get("w") or 34) / 2.0
        return x, y, r * 2, r * 2, shape
    if shape == "text":
        return x, y, 10, 10, shape
    w = float(e.get("w", 150))
    h = float(e.get("h", 56))
    return x, y, w, h, shape


def shape_element(e, geo, default_font):
    cx, cy, w, h, shape = geo
    fill = e.get("fill", "#F2F7FC")
    stroke = e.get("stroke", "#333333")
    sw = e.get("stroke_width", 1.4)
    dash = ' stroke-dasharray="6 4"' if e.get("kind") == "unknown" else ""
    x, y = cx - w / 2.0, cy - h / 2.0
    rx = min(12.0, w / 3.0, h / 3.0)
    if shape in ("rounded_rect",):
        return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" '
                'fill="%s" stroke="%s" stroke-width="%s"%s/>'
                % (x, y, w, h, rx, esc(fill), esc(stroke), sw, dash))
    if shape == "rect":
        return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
                'fill="%s" stroke="%s" stroke-width="%s"%s/>'
                % (x, y, w, h, esc(fill), esc(stroke), sw, dash))
    if shape == "circle":
        return ('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" '
                'stroke-width="%s"/>' % (cx, cy, w / 2.0, esc(fill), esc(stroke), sw))
    if shape == "ellipse":
        return ('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" '
                'stroke="%s" stroke-width="%s"/>'
                % (cx, cy, w / 2.0, h / 2.0, esc(fill), esc(stroke), sw))
    if shape == "hexagon":
        pts = []
        for i in range(6):
            ang = math.pi / 6.0 + i * math.pi / 3.0
            pts.append((cx + (w / 2.0) * math.cos(ang),
                        cy + (h / 2.0) * math.sin(ang)))
        return ('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s"/>'
                % (" ".join("%.2f,%.2f" % p for p in pts), esc(fill), esc(stroke), sw))
    if shape == "diamond":
        pts = [(cx, cy - h / 2.0), (cx + w / 2.0, cy), (cx, cy + h / 2.0),
               (cx - w / 2.0, cy)]
        return ('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s"/>'
                % (" ".join("%.2f,%.2f" % p for p in pts), esc(fill), esc(stroke), sw))
    if shape == "text":
        return ""
    raise SystemExit("unknown shape %r" % shape)


def entity_text(e, geo, default_font):
    cx, cy, w, h, shape = geo
    label = e.get("display", e.get("id"))
    italic = e.get("label_style") == "italic"
    font = max(10.0, float(e.get("font_size", default_font)))
    width_px = max(w - 10, 60)
    lines = wrap_text(label, width_px, font)
    if h > 0 and len(lines) * font * 1.35 > h - 4:
        font = max(9.0, (h - 4) / (len(lines) * 1.35))
    style = 'font-style="italic" ' if italic else ""
    out = []
    total_h = len(lines) * font * 1.35
    y0 = cy - total_h / 2.0 + font * 0.9
    for i, ln in enumerate(lines):
        y = y0 + i * font * 1.35
        if shape == "text":
            anchor, tx = "start", cx
        else:
            anchor, tx = "middle", cx
        out.append('<text x="%.2f" y="%.2f" text-anchor="%s" font-size="%.1f" '
                   'font-family="inherit" %sfill="#111111">%s</text>'
                   % (tx, y, anchor, font, style, esc(ln)))
    return "\n".join(out)


def clip_segment(ax, ay, bx, by, geo):
    """Clip a segment so both ends lie on the border of their node shapes.

    geo: (cx, cy, w, h, shape). Returns ((ax,ay),(bx,by)) adjusted, or None
    if degenerate."""
    cx, cy, w, h, shape = geo
    dx, dy = bx - ax, by - ay
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return None
    # Liang-Barsky against rect for rect-like shapes
    if shape in ("rounded_rect", "rect", "diamond", "hexagon"):
        xmin, ymin = cx - w / 2.0, cy - h / 2.0
        xmax, ymax = cx + w / 2.0, cy + h / 2.0
        p = [-dx, dx, -dy, dy]
        q = [ax - xmin, xmax - ax, ay - ymin, ymax - ay]
        u1, u2 = 0.0, 1.0
        for pi, qi in zip(p, q):
            if abs(pi) < 1e-12:
                if qi < 0:
                    return None
            else:
                t = qi / pi
                if pi < 0:
                    u1 = max(u1, t)
                else:
                    u2 = min(u2, t)
        if u1 > u2:
            return None
        return ((ax + u1 * dx, ay + u1 * dy), (ax + u2 * dx, ay + u2 * dy))
    if shape in ("circle", "ellipse"):
        # scale to unit circle
        rx, ry = w / 2.0, h / 2.0
        rx = max(rx, 1e-6)
        ry = max(ry, 1e-6)
        X0, Y0 = (ax - cx) / rx, (ay - cy) / ry
        DX, DY = dx / rx, dy / ry
        A = DX * DX + DY * DY
        B = 2.0 * (X0 * DX + Y0 * DY)
        C = X0 * X0 + Y0 * Y0 - 1.0
        disc = B * B - 4.0 * A * C
        if disc < 0:
            return None
        sq = math.sqrt(disc)
        t1, t2 = (-B - sq) / (2.0 * A), (-B + sq) / (2.0 * A)
        ts = sorted([t1, t2])
        if t2 < 0 or t1 > 1:
            return None
        u1 = max(0.0, t1)
        u2 = min(1.0, t2)
        return ((ax + u1 * dx, ay + u1 * dy), (ax + u2 * dx, ay + u2 * dy))
    return ((ax, ay), (bx, by))


def edge_path(scene, edge, entities):
    f = entities.get(edge.get("from"))
    t = entities.get(edge.get("to"))
    if f is None or t is None:
        raise SystemExit("edge %r references missing entity" % edge.get("id"))
    ga, gb = node_geo(f, entities), node_geo(t, entities)
    if edge.get("points"):
        pts = [(float(p[0]), float(p[1])) for p in edge["points"]]
        route = [(ga[0], ga[1])] + pts + [(gb[0], gb[1])]
        start = route[0]
        end = route[-1]
        # clip only the first and last segments
        head = clip_segment(route[0][0], route[0][1], route[1][0], route[1][1], ga)
        tail = clip_segment(route[-2][0], route[-2][1], route[-1][0], route[-1][1], gb)
        if head:
            start = head[1]
        if tail:
            end = tail[0]
        d = "M %.2f %.2f " % start
        for p in pts:
            d += "L %.2f %.2f " % p
        d += "L %.2f %.2f" % end
        mid = pts[len(pts) // 2] if pts else ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        return d, mid
    # self loop
    if f is edge.get("from") and edge.get("from") == edge.get("to"):
        x, y = ga[0] + ga[2] / 2.0, ga[1]
        d = ("M %.2f %.2f C %.2f %.2f, %.2f %.2f, %.2f %.2f"
             % (x, y, x + 70, y - 60, x + 70, y + 60, x, y))
        return d, (x + 70, y)
    seg = clip_segment(ga[0], ga[1], gb[0], gb[1], ga)
    if seg is None:
        return None, None
    p1 = seg[1]
    seg2 = clip_segment(ga[0], ga[1], gb[0], gb[1], gb)
    p2 = seg2[0] if seg2 else (gb[0], gb[1])
    d = "M %.2f %.2f L %.2f %.2f" % (p1[0], p1[1], p2[0], p2[1])
    mid = ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)
    return d, mid


def marker_defs(scene, edges):
    used = {}
    for e in edges:
        kind = e.get("kind", "unknown")
        color = e.get("color", "#1A1A1A")
        used.setdefault((MARKER.get(kind, "arrow"), color), True)
    out = []
    for (name, color) in used:
        c = esc(color)
        if name == "arrow":
            out.append('<marker id="mk-arrow-%s" viewBox="0 0 10 10" refX="9" '
                       'refY="5" markerWidth="7" markerHeight="7" '
                       'orient="auto-start-reverse">'
                       '<path d="M 0 0 L 10 5 L 0 10 z" fill="%s"/></marker>' % (c, c))
        elif name == "tbar":
            out.append('<marker id="mk-tbar-%s" viewBox="0 0 10 10" refX="9" '
                       'refY="5" markerWidth="7" markerHeight="7" '
                       'orient="auto-start-reverse">'
                       '<path d="M 9 0 L 9 10" stroke="%s" stroke-width="2.4"/>'
                       '<path d="M 4 0 L 4 10" stroke="%s" stroke-width="1.2"/>'
                       '</marker>' % (c, c, c))
        elif name == "circle":
            out.append('<marker id="mk-circle-%s" viewBox="0 0 10 10" refX="8" '
                       'refY="5" markerWidth="6" markerHeight="6" '
                       'orient="auto-start-reverse">'
                       '<circle cx="5" cy="5" r="4.2" fill="none" stroke="%s" '
                       'stroke-width="2"/></marker>' % (c, c))
    return "\n".join(out)


def render_edges(scene, entities):
    out = []
    for e in scene["edges"]:
        kind = e.get("kind", "unknown")
        if kind not in ALLOWED_KINDS:
            raise SystemExit("edge %r has unknown kind %r" % (e.get("id"), kind))
        color = e.get("color", "#1A1A1A")
        style = e.get("style", "solid")
        dash = {"solid": "", "dashed": ' stroke-dasharray="8 5"',
                "dotted": ' stroke-dasharray="2 4"'}.get(style, "")
        d, mid = edge_path(scene, e, entities)
        if d is None:
            continue
        marker = MARKER[kind]
        mk = (' marker-end="url(#mk-%s-%s)"' % (marker, esc(color))) if marker != "none" else ""
        label = e.get("label") or DEFAULT_EDGE_LABEL.get(kind, "")
        quote = (e.get("evidence") or {}).get("quote", "")
        attrs = ' data-kind="%s" data-strength="%s" data-style="%s"' % (
            esc(kind), esc(e.get("strength", "stated_in_source")), esc(style))
        out.append('<g id="edge-%s"%s>' % (esc(e.get("id", "e?")), attrs))
        out.append('<title>%s -%s-&gt; %s&#10;%s</title>' % (
            esc(e.get("from", "")), esc(kind), esc(e.get("to", "")),
            esc(quote[:200])))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"%s%s/>'
                   % (d, esc(color), dash, mk))
        if label and mid:
            out.append('<text x="%.2f" y="%.2f" text-anchor="middle" '
                       'font-size="12" font-family="inherit" fill="%s" '
                       'stroke="#FFFFFF" stroke-width="3.5" '
                       'paint-order="stroke">%s</text>'
                       % (mid[0], mid[1] - 6, esc(color), esc(label)))
        out.append('</g>')
    return "\n".join(out)


def render_compartments(scene):
    out = []
    for c in scene["compartments"]:
        out.append('<g id="compartment-%s">' % esc(c.get("id", "c?")))
        out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
                   'fill="none" stroke="#8A93A6" stroke-width="1.6" '
                   'stroke-dasharray="10 6"/>'
                   % (c.get("x", 0), c.get("y", 0), c.get("w", 100), c.get("h", 100)))
        out.append('<text x="%.2f" y="%.2f" font-size="14" font-family="inherit" '
                   'fill="#5A6478" font-weight="bold">%s</text>'
                   % (c.get("x", 0) + 8, c.get("y", 0) + 20, esc(c.get("label", ""))))
        out.append('</g>')
    return "\n".join(out)


def render_entities(scene):
    entities = {}
    out = []
    for e in scene["entities"]:
        eid = e.get("id")
        if not eid:
            raise SystemExit("entity without id")
        if eid in entities:
            raise SystemExit("duplicate entity id %r" % eid)
        entities[eid] = e
    for e in scene["entities"]:
        eid = e.get("id")
        geo = node_geo(e, entities)
        quote = (e.get("evidence") or {}).get("quote", "")
        attrs = ' data-kind="%s" data-compartment="%s"' % (
            esc(e.get("kind", "unknown")), esc(e.get("compartment", "")))
        out.append('<g id="entity-%s"%s>' % (esc(eid), attrs))
        out.append('<title>%s&#10;%s</title>' % (esc(e.get("display", eid)),
                                                  esc(quote[:200])))
        body = shape_element(e, geo, 14)
        if body:
            out.append(body)
        out.append(entity_text(e, geo, 14))
        out.append('</g>')
    return "\n".join(out), entities


def render_legend(scene):
    w, h = scene["canvas"]["width_px"], scene["canvas"]["height_px"]
    entries = scene.get("legend", [])
    if not entries:
        return ""
    box_w = min(360, w - 40)
    lx = w - box_w - 16
    ly = 16
    line_h = 22
    box_h = 26 + len(entries) * line_h + 8
    out = ['<g id="legend-box"><rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
           'fill="#FFFFFF" fill-opacity="0.92" stroke="#B0B6C4" stroke-width="1.2" '
           'rx="6"/></g>' % (lx, ly, box_w, box_h)]
    y = ly + 22
    for lg in entries:
        sym = lg.get("symbol", "node")
        color = (lg.get("colors") or ["#1A1A1A"])[0]
        sx, sy = lx + 14, y - 5
        if sym == "arrow":
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                       'stroke-width="2.2" marker-end="url(#mk-arrow-%s)"/>'
                       % (sx, sy, sx + 34, sy, esc(color), esc(color)))
        elif sym == "tbar":
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                       'stroke-width="2.2" marker-end="url(#mk-tbar-%s)"/>'
                       % (sx, sy, sx + 34, sy, esc(color), esc(color)))
        elif sym == "circle":
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                       'stroke-width="2.2" marker-end="url(#mk-circle-%s)"/>'
                       % (sx, sy, sx + 34, sy, esc(color), esc(color)))
        elif sym == "line":
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                       'stroke-width="2.2"/>' % (sx, sy, sx + 34, sy, esc(color)))
        else:  # node / color_patch / text_style
            out.append('<rect x="%.1f" y="%.1f" width="30" height="12" rx="3" '
                       'fill="%s" stroke="#666666" stroke-width="1"/>'
                       % (sx, sy - 4, esc(color)))
        out.append('<text x="%.1f" y="%.1f" font-size="12.5" font-family="inherit" '
                   'fill="#222222">%s</text>'
                   % (lx + 54, y, esc(lg.get("item", ""))))
        y += line_h
    return "\n".join(out)


def render_chart(scene):
    chart = scene.get("chart")
    if not chart:
        return ""
    w, h = scene["canvas"]["width_px"], scene["canvas"]["height_px"]
    left, top, cw, ch = 90, 70, w - 150, h - 200
    out = ['<g id="chart">']
    xvals = chart["x"]["values"]
    yvals = []
    for s in chart["series"]:
        yvals.extend(s.get("values", []))
    if not yvals:
        return ""
    ymax = max(max(yvals) * 1.15, 1e-9)
    ymin = min(min(yvals), 0.0)
    if ymin == 0.0 and min(yvals) < 0:
        ymin = min(yvals) * 1.15
    n = len(xvals)
    kind = chart.get("kind", "bar")
    # axes
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333" '
               'stroke-width="1.6"/>' % (left, top, left, top + ch))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333" '
               'stroke-width="1.6"/>' % (left, top + ch, left + cw, top + ch))
    def yp(v):
        return top + ch - (v - ymin) / (ymax - ymin) * ch
    def xp(i):
        return left + (i + 0.5) * cw / n
    # ticks (5 on y, all on x)
    for k in range(6):
        v = ymin + (ymax - ymin) * k / 5.0
        yy = yp(v)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#999" '
                   'stroke-width="1"/>' % (left - 4, yy, left, yy))
        out.append('<text x="%.1f" y="%.1f" text-anchor="end" font-size="12" '
                   'font-family="inherit">%.3g</text>'
                   % (left - 8, yy + 4, v))
    for i, xv in enumerate(xvals):
        xx = xp(i)
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="12" '
                   'font-family="inherit">%s</text>'
                   % (xx, top + ch + 18, esc(str(xv))))
    out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="13" '
               'font-family="inherit" font-weight="bold">%s</text>'
               % (left + cw / 2, top + ch + 40, esc(chart["x"].get("label", ""))))
    out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="13" '
               'font-family="inherit" font-weight="bold" transform="rotate(-90 %.1f %.1f)">%s</text>'
               % (left - 55, top + ch / 2, left - 55, top + ch / 2,
                  esc(chart["y"].get("label", ""))))
    # series
    for s in chart["series"]:
        color = s.get("color", "#1F77B4")
        vals = s.get("values", [])
        errs = s.get("error") or []
        sig = s.get("significant") or []
        if kind == "bar":
            bw = min(cw / n / (len(chart["series"]) + 1), 60)
            for i, v in enumerate(vals):
                xx = left + (i + 0.5) * cw / n + \
                    (chart["series"].index(s) - (len(chart["series"]) - 1) / 2.0) * bw
                y0 = yp(min(v, 0.0)) if v < 0 else top + ch
                yy = yp(v)
                out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
                           'fill="%s" stroke="#444" stroke-width="0.8"/>'
                           % (xx - bw / 2, min(y0, yy), bw, abs(y0 - yy), esc(color)))
                if i < len(errs) and errs[i]:
                    ey = errs[i] / (ymax - ymin) * ch
                    out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" '
                               'stroke="#222" stroke-width="1.4"/>'
                               % (xx, yp(v + errs[i]), xx, yp(v - errs[i])))
                if i < len(sig) and sig[i]:
                    out.append('<text x="%.2f" y="%.2f" text-anchor="middle" '
                               'font-size="14" font-family="inherit">*</text>'
                               % (xx, yp(v + (errs[i] if i < len(errs) else 0)) - 8))
        else:
            pts = ["%.2f,%.2f" % (xp(i), yp(v)) for i, v in enumerate(vals)]
            out.append('<polyline points="%s" fill="none" stroke="%s" '
                       'stroke-width="2.2"/>' % (" ".join(pts), esc(color)))
            for i, v in enumerate(vals):
                out.append('<circle cx="%.2f" cy="%.2f" r="4" fill="%s" '
                           'stroke="#fff" stroke-width="1"/>'
                           % (xp(i), yp(v), esc(color)))
                if i < len(errs) and errs[i]:
                    out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" '
                               'stroke="%s" stroke-width="1.4"/>'
                               % (xp(i), yp(v + errs[i]), xp(i), yp(v - errs[i]),
                                  esc(color)))
    # auto legend for series
    ly = top
    for s in chart["series"]:
        out.append('<rect x="%.1f" y="%.1f" width="14" height="10" fill="%s" '
                   'stroke="#555" stroke-width="0.8"/>'
                   % (left + cw + 14, ly, esc(s.get("color", "#1F77B4"))))
        out.append('<text x="%.1f" y="%.1f" font-size="12.5" '
                   'font-family="inherit">%s</text>'
                   % (left + cw + 34, ly + 10, esc(s.get("label", s.get("id", "")))))
        ly += 22
    out.append('</g>')
    return "\n".join(out)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 render_svg.py scene.json out.svg")
    scene = load_scene(sys.argv[1])
    w, h = scene["canvas"]["width_px"], scene["canvas"]["height_px"]
    entities_xml, entities = render_entities(scene)
    edge_markers = marker_defs(scene, scene["edges"])
    out = []
    out.append('<?xml version="1.0" encoding="UTF-8"?>')
    out.append('<!-- Generated by render_svg.py from scene.json (schema %s). '
               'Edit this SVG directly (labels, colors, positions) or edit the '
               'scene and re-render. -->' % SCHEMA)
    out.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
               'width="%d" height="%d" role="img" '
               'font-family="Arial, Helvetica, sans-serif">'
               % (w, h, w, h))
    out.append('<title>%s</title>' % esc(scene.get("title", "")))
    out.append('<defs>%s</defs>' % edge_markers)
    out.append('<g id="layer-title"><text x="24" y="34" font-size="22" '
               'font-weight="bold" font-family="inherit" fill="#111">%s</text></g>'
               % esc(scene.get("title", "")))
    out.append('<g id="layer-compartments">%s</g>' % render_compartments(scene))
    out.append('<g id="layer-edges">%s</g>' % render_edges(scene, entities))
    out.append('<g id="layer-entities">%s</g>' % entities_xml)
    out.append('<g id="layer-labels"></g>')
    out.append('<g id="layer-chart">%s</g>' % render_chart(scene))
    out.append('<g id="layer-legend">%s</g>' % render_legend(scene))
    if scene.get("note"):
        out.append('<g id="layer-footnote"><text x="24" y="%d" font-size="12" '
                   'font-family="inherit" fill="#555">%s</text></g>'
                   % (h - 18, esc(scene["note"])))
    out.append('</svg>')
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("wrote %s (%d bytes, %d entities, %d edges)"
          % (sys.argv[2], len("\n".join(out)), len(scene["entities"]),
             len(scene["edges"])))


if __name__ == "__main__":
    main()
