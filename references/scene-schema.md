# Scene JSON schema (`scene.json`)

The scene is the single source of truth for every renderer (SVG, PNG, PDF).
All renderers read the same file, so the exports cannot diverge in content.

JSON, UTF-8. Coordinates are canvas pixels at 96 dpi.

## Top level

| field | required | meaning |
|-|-|-|
| `schema_version` | yes | `"biological-mechanism-scene/v1"` |
| `title` | yes | figure title (short) |
| `case_id` | no | task case id, if known |
| `canvas` | no | `{"width_px": 1600, "height_px": 1200}` default |
| `note` | no | one-line figure note (rendered as footnote) |
| `compartments` | yes | array (may be empty) |
| `entities` | yes | array |
| `edges` | yes | array |
| `legend` | yes | array; generated from encodings actually used |
| `chart` | no | chart spec (only for data-chart cases) |
| `sources` | yes | list of material files with sha256 |

## Compartment

| field | required | meaning |
|-|-|-|
| `id` | yes | unique string, used by `entities[].compartment` |
| `label` | yes | display name |
| `x, y, w, h` | yes | region rect |
| `style` | no | `"region"` (default, dashed border) |

Compartments draw first, below everything else.

## Entity

| field | required | meaning |
|-|-|-|
| `id` | yes | unique; also the SVG group id prefix `entity-<id>` |
| `display` | yes | display label text |
| `kind` | yes | `protein` \| `gene` \| `complex` \| `cell` \| `organelle` \| `small_molecule` \| `process` \| `unknown` |
| `compartment` | no | compartment id; omit for top-level cells |
| `x, y` | yes | center coordinates |
| `w, h` | no | node size; default 150×56 (circle: r=34) |
| `shape` | no | `rounded_rect` (default) \| `rect` \| `circle` \| `ellipse` \| `hexagon` \| `diamond` \| `text` |
| `fill` | no | fill color `#RRGGBB`; default `#F2F7FC` |
| `stroke` | no | default `#333333` |
| `stroke_width` | no | default 1.4 |
| `label_style` | no | `roman` (default) \| `italic` (genes) |
| `species` | no | source organism, e.g. `Homo sapiens` |
| `canonical_id` | no | HGNC / UniProt / GO id when known from source |
| `members` | no | list of complex members |
| `evidence` | **yes** | see Evidence |
| `notes` | no | free text |

Node shapes are fixed by `kind` unless `shape` is set explicitly:
protein→rounded_rect, gene→rect (italic label), complex→hexagon,
small_molecule→circle, cell→rounded_rect large, organelle→ellipse,
process→diamond, unknown→rounded_rect dashed stroke.

## Edge

| field | required | meaning |
|-|-|-|
| `id` | yes | unique; SVG group id `edge-<id>` |
| `from`, `to` | yes | entity ids that exist |
| `kind` | yes | see `references/interaction-semantics.md` |
| `label` | no | short edge label (e.g. `phosphorylates`, `Ub`) |
| `style` | no | `solid` (default) \| `dashed` (inferred) \| `dotted` (uncertain) |
| `color` | no | default `#1A1A1A` |
| `strength` | no | `stated_in_source` (default) \| `inferred` \| `uncertain` |
| `points` | no | optional routing waypoints `[[x,y],...]`; renderer connects node borders through them |
| `evidence` | **yes** | see Evidence |
| `uncertainty` | no | free text; must be non-empty when `strength` is `uncertain` or `unknown` |

Arrowhead per kind (renderer applies automatically): activation→arrow;
inhibition→T-bar; phosphorylation/dephosphorylation/ubiquitination→circle;
degradation/recruitment/transport/conversion/neutral→arrow; binding→plain
line (no head); unknown→dashed line with `?` label.

## Legend entry

| field | required | meaning |
|-|-|-|
| `id` | yes | unique |
| `item` | yes | human-readable legend text |
| `symbol` | no | one of: `arrow`, `tbar`, `circle`, `line`, `node`, `color_patch`, `text_style` |
| `colors` | no | list of colors this entry covers, e.g. `["#E63946"]` |
| `mapped_from` | yes | what real encoding this documents, e.g. `"edge kind 'inhibition' used on edges e4,e7"` or `"node fill = log2FC >= 1 (source: supp table S2)"` |

Coverage rule checked by the verifier: every `(kind,color,style)` tuple used
by edges and every distinct entity fill color must be covered by at least
one legend entry (colors match, symbol matches the edge kind's arrowhead or
`node`/`color_patch` for fills). Category colors that simply group entities
also need a legend entry saying what group they mean.

## Evidence (shared by entities and edges)

| field | required | meaning |
|-|-|-|
| `quote` | yes | verbatim sentence from the material (may be translated; mark `[translated]`) |
| `source` | yes | file name as given in the case |
| `page` | no | PDF page number |
| `locator` | no | section / figure legend / table cell, e.g. `"Fig. 3B"`, `"Results §2 para 3"` |

## Chart cases

`chart` is `null` or omitted for mechanism figures. For data charts:

```json
"chart": {
  "kind": "bar|line|scatter|box",
  "x": {"label": "Time (h)", "values": [0,6,12,24,48]},
  "y": {"label": "Relative mRNA", "unit": "fold vs 0h"},
  "series": [
    {"id":"s1","label":"GeneX KD","color":"#E63946","marker":"circle",
     "values":[1.0,0.9,0.4,0.2,0.1],"error":[0.05,0.08,0.06,0.03,0.02],
     "significant":[false,false,true,true,true],
     "evidence":{"quote":"...","source":"data.csv","locator":"rows 3-7"}}
  ]
}
```

Every series needs its own evidence. Values come only from the actual data
files. The renderer draws axes with units, series with colors, error bars,
and significance markers (`*` = p<0.05, `**` = p<0.01 — only when the source
states significance); every color and marker appears in the legend.

## Sources

```json
"sources": [{"file":"paper.pdf","sha256":"...","kind":"primary_pdf"}]
```

Compute with `sha256sum` (or `certutil -hashfile` on Windows).
