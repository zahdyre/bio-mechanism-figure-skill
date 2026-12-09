# Workorder routing

The case's `case.json` + `task.md` state the task, and
`/input/artifacts/figure-workorder.json` is the authoritative drawing order
(target figure, materials, constraints, defects to fix). Route by what the
workorder asks, then follow the pipeline in SKILL.md. When the workorder and
this reference disagree, the workorder wins — and the disagreement itself
goes into `changes`.

## Kind A — draw from primary material (paper/passage)

Task: produce a mechanism/pathway figure for a described system.

- Sources: paper PDF (parse with pdftotext; render the page image to check a
  referenced figure), any supplemental text/data files.
- Required pipeline stages: extract → normalize → layout → render → export →
  verify → result.
- Load: entity-naming.md, interaction-semantics.md, layout-rules.md,
  scene-schema.md.
- Typical request budget: read (2), pdftotext (1–2), scene write (1),
  render+export (1), verify+fix (2–4), result (1–2).

## Kind B — redraw / fix an existing figure

Task: edit a provided figure (usually a wrong or poor pathway drawing; the
task lists the defects to correct, e.g. reversed direction, missing legend,
receptor inside the cell).

- Do NOT redraw everything: extract the provided SVG's elements into the
  scene (ids, labels, positions), then apply only the corrections the task
  names, keep unchanged ids, and record every change in `changes`.
- If the provided figure is only a bitmap, rebuild the scene from it and the
  material, then apply corrections; note the reconstruction in `changes`.
- Corrections must come from the material, not aesthetics: each fix quotes
  the sentence that justifies it.
- Extra checks after editing: legend coverage re-verified, direction of each
  edited edge re-checked against its quote, all original defects gone from
  the exported files.
- Load additionally: output-contract.md (change record rules).

## Kind C — chart from actual source data

Task: plot provided data (table/CSV/supplement) as a figure.

- Read the data file directly; copy numbers verbatim; record file + row
  range in each series' evidence. Do not estimate values from an image.
- Build `scene.chart` per scene-schema.md; x/y labels with units; error bars
  and significance markers only from the source.
- Legend lists every series color + marker + meaning.
- Load additionally: data-encoding.md.

## Universal routing rules

- Unknown workorder type: fall back to Kind A pipeline and state the
  assumption in `result.json.limits`.
- Material missing or unreadable: produce the best partial result from what
  exists, mark `status: "partial"`, and list exactly what was missing.
- A case may combine kinds (e.g. draw pathway panel A + data chart panel B):
  run both, share one scene with both `entities/edges` and `chart`, and one
  combined figure, or two separate figures named per the contract.
