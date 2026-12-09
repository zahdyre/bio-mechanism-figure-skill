# Legend and data encoding

The legend is not decoration. It documents what each visual channel means,
and it must be generated from the encodings the figure actually uses. The
verifier enforces this mechanically: every color and every edge
`(kind,color,style)` tuple in the scene must be covered by a legend entry.

## Encoding rules

1. One visual channel, one meaning, one legend entry.
   - Arrowhead = relation type (see interaction-semantics.md).
   - Line style = evidence strength.
   - Node color = exactly one of: a data channel (expression level, fold
     change, significance class, timepoint) OR a category grouping. State
     which in `mapped_from`.
   - Node size = a magnitude only when the legend says so (e.g. "node area ∝
     expression").
2. Do not reuse one color for two unrelated meanings in the same figure.
3. Thresholds must be stated: `"fill #E63946 = log2FC ≥ 1 (up)"`,
   `"fill #457B9D = log2FC ≤ −1 (down)"`, `"fill #F2F7FC = unchanged"`.
4. If the source gives no numeric values, node color may only encode the
   entity kind/category, and the legend must say that.

## Building the legend

- List every edge kind used, per line style: `"activation, solid"`,
  `"inhibition, solid"`, `"binding"`, `"activation, dotted (uncertain)"`.
- List every distinct node fill color with its meaning.
- Add one entry per shape if shapes encode categories (e.g. hexagon =
  complex, diamond = process) — recommended but optional.

## Chart cases (actual source data)

- Values come only from the provided data files (CSV/XLS/table in the
  paper). Copy the numbers as-is; record the file and cell range in
  evidence. If a number is only readable in a figure image, use the
  data-file values instead and note the discrepancy in `uncertainties`.
- Axes carry labels and units from the source.
- Error bars are drawn only from source error values. Never invent ±.
- Significance markers (`*`, `**`, `***`) are drawn only when the source
  reports significance; the legend or a footnote must state the thresholds
  as the source states them.
- Log scales: only when the source plots log scale; state it on the axis.

## Data channel → figure check (before rendering)

Write one line per encoding:
`channel → data → source`, e.g. `"node fill → log2FC → supp table S2, col 4"`.
Put these lines in `provenance.md`; the legend entries carry the same
mapping in `mapped_from`.
