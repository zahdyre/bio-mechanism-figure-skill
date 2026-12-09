# Interaction semantics: verb → edge kind

Every relation in the material maps to exactly one edge kind. The arrowhead
encodes the relation type; the line style encodes evidence strength. If a
sentence says two things about one relation (e.g. "X binds and activates
Y"), draw the edge that the sentence's main claim asserts, and put the
second relation in the edge label or `notes`.

## Verb mapping table

| verb in source (EN / 中文) | edge kind | arrowhead | label example |
|-|-|-|-|
| activate, promote, induce, enhance, up-regulate / 激活、促进、上调、诱导、增强 | `activation` | arrow → | `activates` |
| inhibit, suppress, block, repress, down-regulate, antagonize / 抑制、阻断、下调、拮抗、负调控 | `inhibition` | T-bar ⊣ | `inhibits` |
| phosphorylate / 磷酸化 | `phosphorylation` | circle → | `P` |
| dephosphorylate / 去磷酸化 | `dephosphorylation` | circle → | `de-P` |
| ubiquitinate, polyubiquitinate / 泛素化 | `ubiquitination` | circle → | `Ub` |
| degrade, promote degradation / 降解 | `degradation` | arrow → | `degrades` |
| bind, interact, associate, assemble, form a complex with / 结合、相互作用、组装、形成复合物 | `binding` | plain line ─ | `binds` |
| recruit / 招募、募集 | `recruitment` | arrow → | `recruits` |
| transport, translocate, import, export, secrete, internalize / 转运、易位、入核、出核、分泌、内吞 | `transport` | arrow → | `translocates` |
| convert, catalyze, produce, generate / 转化、催化、产生、生成 | `conversion` | arrow → | `produces` |
| regulate, modulate, affect (sign not stated) / 调控（未指明方向） | `neutral` | arrow → | `regulates` |
| may, might, possibly, is thought to + any verb / 可能、或许、被认为 | same kind | same head, **dotted** | as verb |
| relation asserted but direction unclear | `unknown` | dashed line + `?` | `?` |

Arrowheads are applied by the renderer from `kind`; do not hand-draw heads.

## Direction

- The edge always points from the actor to the acted-on entity, following
  the source sentence. Passive voice must be inverted carefully:
  "B is phosphorylated by A" ⇒ edge `A → B`, kind `phosphorylation`.
- If the source only says "A and B interact" with no direction, use
  `binding` (undirected) — do not invent a direction.
- Transport edges must start in the source compartment and end in the
  destination compartment stated by the source.

## Evidence strength → line style

| strength | line style | when to use |
|-|-|-|
| `stated_in_source` | solid | the source asserts the relation directly |
| `inferred` | dashed | you reconstructed it from context (e.g. pathway order implied, not stated); write the inference in `uncertainty` |
| `uncertain` | dotted | source hedges ("may", "suggested", "possibly") |

The legend must contain one entry per `(kind, color, style)` tuple actually
used, e.g. `"inhibition, solid"` and `"activation, dotted"` are two entries.

## Unsupported claims

- A relation that appears only in your background knowledge, not in the
  material, MUST NOT be drawn. If it is needed to make the pathway
  continuous, draw the gap as two entities with no edge and record the
  missing link in `uncertainties`.
- "Regulation by" without a sign is `neutral`, never `activation`.
