---
name: bio-mechanism-figure
description: >-
  Create, redraw, or fix biological mechanism and pathway diagrams and
  source-data charts from primary scientific materials (papers, figures, data
  tables). Extracts entities, interactions, compartments, and data with
  verbatim evidence, renders a layered editable SVG with semantic arrow
  markers and legend entries generated from the encodings actually used,
  exports real PNG/PDF previews, and verifies provenance and
  legend-to-figure consistency. Use when a task asks to draw a mechanism or
  pathway diagram, chart experimental data, or edit a biological figure.
---

# Biological Mechanism & Pathway Figure Skill

Purpose: turn scientific materials into figures that can be audited line by
line. Every entity and every edge must trace to the source; the legend must
be generated from the encodings actually used in the drawing; the SVG source
must be layered, editable, and re-exportable.

## Hard rules (apply to every case, no exceptions)

1. Never invent entities, interactions, values, or sources. Only use what the
   provided materials state. Anything the material does not support is marked
   `unknown` and listed in the uncertainty record.
2. Every entity and every edge carries `evidence`: a verbatim quote plus the
   source file and locator (page/section/figure legend).
3. The legend is generated from the encodings actually used in the figure —
   never copied by hand from a template.
4. Always deliver: editable layered SVG + real PNG + real PDF, plus the
   scene JSON that produced them. The scene JSON is the single source of
   truth for all three.
5. Honest status: a partial result must say what is missing and why. Never
   report a check as passed unless the script actually ran and passed.
6. Read actual files. Do not assume source content from file names or labels.

## Workflow (follow in order; save partial deliverables early)

`$SKILL_DIR` is the directory containing this SKILL.md. In the evaluation
environment the Skill is installed at `/skills/weekly-skill`; verify with
`ls /skills/weekly-skill/scripts/render_svg.py`. If that path is missing,
locate the scripts with `find / -name render_svg.py 2>/dev/null | head -5`
and use the directory containing them. Then run every command below with
that directory.

Step 0 — Read the task.
Read `/input/case.json`, the case `task.md`, and every file under
`/input/artifacts/` — especially `figure-workorder.json`, the authoritative
drawing order (target figure, source materials, constraints, defects to
fix). Record:
- `case_id` and the `output_contract` field list. The fixed field set is:
  `case_id`, `status`, `editable_source`, `export_artifact`, `content_map`,
  `compliance_checks`, `exceptions` — every one must appear in the final
  `result.json`.
- All material file paths (paper PDFs, data files, existing figures).
- Compute sha256 of each material file and keep a `sources` list.

Step 1 — Extract (work products under `/app/work/`).
- Parse PDFs with `pdftotext -layout` (text tool). For figures in the PDF,
  use the render tool to view the relevant page image if a drawing task
  references a specific figure.
- Extract entities (gene/protein/complex/cell type/organelle/compartment/
  small molecule), interactions (verb, direction, sign), compartments, and
  numeric data series. Write `entities.md`, `edges.md`, and, for chart
  cases, `chart-data.csv` — each row with a verbatim quote and locator.
- Record conflicts: if the figure and the text disagree, trust the text,
  keep the figure's claim in the change record, and flag it.

Step 2 — Normalize and classify.
Apply `references/entity-naming.md` (gene vs protein, species, complexes,
synonyms, canonical IDs) and `references/interaction-semantics.md`
(verb → edge kind, arrowhead, line style, evidence strength).

Step 3 — Layout.
Apply `references/layout-rules.md` (compartment placement, membrane
topology, upstream→downstream direction, branches and feedback loops, node
shapes, density limits). Then assemble `scene.json` exactly per
`references/scene-schema.md`. Assign each entity x/y inside its compartment;
edges connect by node id — the renderer draws the geometry.

Step 4 — Charts.
If the case is a chart, follow `references/data-encoding.md`: build
`scene.chart` (with its `series`) only from the actual source data read from
the files (values, units, error bars, significance markers). Map color/size/
line width to data channels and declare each mapping in the legend.

Step 5 — Render the SVG.
Run: `mkdir -p /app/work /app/output`, then
`python3 $SKILL_DIR/scripts/render_svg.py /app/work/scene.json /app/output/figure.svg`
(`$SKILL_DIR` = directory containing this SKILL.md; use `python` if
`python3` is absent). The script emits layered groups
(`layer-compartments`, `layer-edges`, `layer-entities`, `layer-labels`,
`layer-legend`, `layer-title`), stable ids, semantic `data-*` attributes,
and a legend built from the encodings used.

Step 6 — Export PNG/PDF.
Run: `python3 $SKILL_DIR/scripts/export_previews.py /app/work/scene.json /app/output/figure.svg /app/output/`
It tries cairosvg → rsvg-convert → headless chromium, and falls back to
matplotlib rendering from the same scene JSON; it writes
`export_report.json` stating which engine produced each file.

Step 7 — Verify (mandatory gate).
Run: `python3 $SKILL_DIR/scripts/verify_artifacts.py /app/work/scene.json /app/output/`
Fix every error and re-run until it passes. Keep `verification.json` and
`provenance.md` (generated from scene evidence). Then INSPECT PIXELS: open
`/app/output/figure.png` with the image viewer and check visually —
overlapping labels, text clipped at canvas edges, arrowheads/markers
rendering, legend swatches matching the colors on the figure. Fix the
scene/SVG and re-export until clean; record what you inspected in
`compliance_checks`. Never hand over a figure that did not pass both the
script and the visual check.

Step 8 — Assemble results.
Follow `references/output-contract.md`: write `/app/output/result.json`
with the seven contract fields — `case_id`, `status`, `editable_source`,
`export_artifact`, `content_map`, `compliance_checks`, `exceptions` — plus
honest `sources`, `uncertainties`, `changes`, `limits`, and artifact paths.
`editable_source` points at the layered SVG (and its scene JSON);
`export_artifact` lists the real PNG/PDF with the export engine that
produced them; `content_map` maps every drawn element to its source quote;
`compliance_checks` reports the verifier result and the pixel inspection;
`exceptions` records every missing/ambiguous item and how it was handled.

## Editing or fixing an existing figure

When the task fixes/redraws a provided figure: load the provided SVG if one
exists, extract its entities/edges/legend into the scene, change only what
the task requires, keep unchanged element ids where possible, record every
change (what, why, source) in the change record, then re-render and
re-verify. If no source file is provided, redraw from the material and note
that the reconstruction is new.

## Budget and failure handling

- Budget: ≤64 model requests, ≤900 s per case. Plan roughly 8–15 requests:
  read inputs (1–2), parse PDFs (1–2), write scene (1), run render+export
  (1–2), verify+fix (2–4), assemble results (1–2). Batch file writes; run
  each script once per fix round. Save partial deliverables immediately.
- Missing export engine: the script falls back automatically and records it.
- Unreadable PDF: use the OCR tool if present; otherwise state the limit in
  `limits` and extract from whatever text is available.
- Contradictory material: trust the text, flag the figure, record both.
- Never fabricate missing software state or scientific data.

## Deliverables per case (under /app/output/)

`figure.svg`, `figure.png`, `figure.pdf`, `scene.json` (copy of the scene
that produced them), `provenance.md`, `verification.json`,
`export_report.json`, `result.json` — plus anything else the
`output_contract` requires.

## Minimal example

`example/` contains a fully annotated example scene
(`example/example-scene.json`, marked EXAMPLE, from a textbook EGFR→RAS→MAPK
summary). Run it once to confirm the toolchain:
`python3 $SKILL_DIR/scripts/render_svg.py example/example-scene.json work/example.svg`
then steps 6–7 on that scene. It is an illustration, not a case answer.
