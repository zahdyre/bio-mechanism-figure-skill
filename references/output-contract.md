# Output contract and result.json

## Read the contract first

`/input/case.json` carries an `output_contract` field list. The fixed set
for this task is:

`case_id`, `status`, `editable_source`, `export_artifact`, `content_map`,
`compliance_checks`, `exceptions`

The authoritative drawing order is `/input/artifacts/figure-workorder.json`
(target figure, materials, constraints, defects to fix). Read it first; it
overrides any assumption in this Skill when the two disagree.

## result.json shape (all seven fields required)

```json
{
  "case_id": "<from /input/case.json>",
  "status": "complete | partial",
  "editable_source": {
    "svg": "figure.svg",
    "scene": "scene.json",
    "notes": "layered SVG with stable ids; edit and re-export"
  },
  "export_artifact": {
    "png": {"file": "figure.png", "engine": "cairosvg|rsvg-convert|chromium|matplotlib"},
    "pdf": {"file": "figure.pdf", "engine": "cairosvg|rsvg-convert|chromium|matplotlib"},
    "report": "export_report.json"
  },
  "content_map": {
    "entities": [{"id": "EGFR", "label": "EGFR", "kind": "protein",
                  "source": "paper.pdf", "page": 3, "locator": "Fig 3 legend",
                  "quote": "..."}],
    "edges": [{"id": "e1", "from": "EGFR", "to": "GRB2", "kind": "recruitment",
               "source": "paper.pdf", "page": 4, "locator": "Results, para 2",
               "quote": "..."}],
    "legend": [{"item": "activation", "mapped_from": "edge kind activation"},
               {"item": "up-regulated (red)", "mapped_from": "node fill = log2FC >= 1, supp table S2"}]
  },
  "compliance_checks": {
    "verification": "verification.json",
    "verification_passed": true,
    "pixel_inspection": {
      "inspected": true,
      "findings": ["no label overlaps", "markers render", "legend colors match figure"],
      "fixes": []
    }
  },
  "exceptions": [
    {"element": "edge:e9", "issue": "source does not state direction",
     "handled_by": "drawn as neutral edge; listed in uncertainties"},
    {"element": "chart:series2", "issue": "error bars absent in source",
     "handled_by": "no error bars drawn"}
  ],
  "summary": "<2-3 sentences: what was drawn and from which materials>",
  "sources": [{"file": "paper.pdf", "sha256": "...", "kind": "primary_pdf"}],
  "uncertainties": [],
  "changes": [{"what": "renamed P65 to RELA", "why": "source Fig 3 uses RELA",
               "source": "paper.pdf p.6"}],
  "limits": []
}
```

## Field semantics

- `editable_source` — the artifact a reviewer can open, edit a label, and
  re-export: the layered SVG plus its scene JSON.
- `export_artifact` — the real exported PNG and PDF with the engine that
  actually produced them (from `export_report.json`; never claim an engine
  that did not run).
- `content_map` — the traceability chain: every drawn entity, every edge,
  every legend entry → source file + locator + verbatim quote.
- `compliance_checks` — mechanical verification result plus the pixel
  inspection (you must open the PNG and look at it: overlaps, clipped text,
  marker rendering, legend-vs-figure colors).
- `exceptions` — every missing, ambiguous, or contradictory item and how it
  was handled. Empty array only when nothing needed handling.

## Honesty rules

- `status` is `complete` only when every required artifact exists, the
  verifier passed, and the pixel inspection found nothing unfixed.
  Otherwise `partial` with the missing parts in `limits`.
- `uncertainties` lists every element whose reading was ambiguous and how it
  was resolved; `limits` lists what could NOT be produced and why.
- `changes` records every edit decision (rename, merge, split, reposition,
  recoloring) with reason and source — this is the source-preserving edit
  record reviewers re-check.
- If a required deliverable cannot be produced, include the field with
  `null` and explain in `exceptions`/`limits`. Do not fabricate files,
  values, or tool outputs.
- `result.json` must be valid JSON (UTF-8, no NaN/Infinity).

## provenance.md

Regenerate from the scene before finishing: one section per entity and per
edge with `id → display name ← quote ← source file (page, locator)`, plus
the data-channel mapping lines (see data-encoding.md). This is the
human-readable half of `content_map`.

## Change record on edits

When the task edits an existing figure: list every changed element id, old
value → new value, reason, and source. Unchanged elements are listed once as
"kept as provided".
