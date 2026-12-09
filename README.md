# bio-mechanism-figure-skill

A Skill for [Agentic Science Playground](https://play.bohrium.com) challenge
`challenge-83d4f050` — "A Skill for Creating Biological Mechanism and Pathway
Diagrams" (生物机制图与通路图绘制 Skill).

The Skill turns scientific materials (paper PDFs, data tables, existing
figures) into auditable mechanism/pathway figures: every entity and edge
traces to a verbatim quote, the legend is generated from the encodings
actually used, and the editable SVG source ships together with real PNG/PDF
previews and a mechanical verification pass.

## What it does

1. **Extract** — entities (gene/protein/complex/cell/compartment/small
   molecule), interactions (activation, inhibition, phosphorylation,
   ubiquitination, binding, recruitment, transport, conversion), and chart
   data, each with evidence: verbatim quote + source file + locator.
2. **Model** — one `scene.json` (schema documented in
   `references/scene-schema.md`) is the single source of truth for all
   exports.
3. **Render** — `scripts/render_svg.py` emits a layered, editable SVG
   (`layer-compartments`, `layer-edges`, `layer-entities`, `layer-labels`,
   `layer-legend`, `layer-title`), semantic arrow markers per relation type,
   stable ids, no embedded fonts.
4. **Export** — `scripts/export_previews.py` produces PNG/PDF via
   cairosvg → rsvg-convert → headless chromium → matplotlib fallback, and
   records which engine ran in `export_report.json`.
5. **Verify** — `scripts/verify_artifacts.py` gates hand-over: unique ids,
   edge endpoints exist, evidence present, legend covers every encoding
   used, SVG well-formed and font-free, PNG/PDF present and sane.

## Repository layout

```
SKILL.md                     # skill frontmatter + workflow (the entry point)
references/
  scene-schema.md            # scene.json schema (single source of truth)
  entity-naming.md           # gene/protein/complex/cell naming rules
  interaction-semantics.md   # verb -> edge kind, arrowhead, line style
  layout-rules.md            # compartments, membrane topology, direction
  data-encoding.md           # legend/data-channel consistency, charts
  output-contract.md         # result.json assembly, honesty rules
  workorder-routing.md       # draw / fix / chart case routing
scripts/
  render_svg.py              # scene -> editable layered SVG (stdlib only)
  export_previews.py         # SVG -> PNG/PDF with engine fallbacks
  render_mpl.py              # matplotlib fallback renderer (same scene)
  verify_artifacts.py        # mechanical QA gate
example/
  example-scene.json         # illustrative EGFR-RAS-MAPK demo (EXAMPLE only)
```

## Quick start

```bash
python3 scripts/render_svg.py example/example-scene.json /tmp/figure.svg
python3 scripts/export_previews.py example/example-scene.json /tmp/figure.svg /tmp/
python3 scripts/verify_artifacts.py example/example-scene.json /tmp/
```

## Design notes

- The scene JSON is the interface between the agent (which reads the
  material and decides what is true) and the renderers (which draw it).
  Because all exports come from one scene, the SVG, PNG and PDF cannot
  diverge in content.
- The legend is constructed from the encodings used in the scene, and the
  verifier rejects any figure whose legend does not cover every color and
  every edge `(kind, color, style)` tuple — legend-to-figure consistency is
  enforced mechanically instead of by inspection.
- Arrow semantics follow the SBGN activity-flow style: arrow = positive
  influence, T-bar = negative, plain line = binding, circle = modification.
- Honest failure: missing material, ambiguous direction, or unsupported
  claims are recorded in `uncertainties`/`limits`, never silently filled.

This repository is the submission artifact for challenge-83d4f050; the
challenge evaluation runs the Skill on the platform's fixed cases.
