# Layout rules

Layout carries meaning. A receptor drawn inside the cell, or a pathway
drawn upstream-downstream reversed, states a wrong mechanism even if every
node and edge is individually correct.

## Compartment placement (vertical convention)

| position (top→bottom) | compartment |
|-|-|
| top | extracellular space |
| below | plasma membrane (a band ~60–90 px tall spanning the width) |
| below | cytoplasm (largest region) |
| inside cytoplasm | organelles (mitochondria, ER, lysosome, endosome) |
| bottom | nucleus (rounded region, typically right or center-bottom) |

Horizontal convention (alternative when the source uses left→right flow):
extracellular left → membrane → cytoplasm → nucleus right. Pick ONE
convention per figure; do not mix.

## Membrane proteins

- Extracellular domain: above the membrane band.
- Transmembrane region: inside the membrane band.
- Intracellular domain: below the band.
- If the source only names the receptor without topology, place the entity
  spanning the membrane band with the label centered; note the assumption.
- Ligands bind from the extracellular side: place ligand entities above
  their receptors.

## Pathway direction

- Upstream → downstream: top → bottom (or left → right). Sort the layer of
  each entity by the first sentence that orders them; never guess order.
- Branch points: one upstream node, multiple downstream nodes side by side.
- Feedback loops (e.g. "X inhibits its own activator Y"): route the edge
  OUTSIDE the main axis (far side of the compartment), curved, so it does
  not cross unrelated nodes. A feedback edge keeps the same arrowhead
  semantics.
- Parallel paths: draw side by side in the same vertical band.

## Node shapes (defaults, override only with reason)

protein = rounded rect; gene = rect with italic label; complex = hexagon;
small molecule = circle; cell = large rounded container; organelle =
ellipse; process/activity = diamond; unknown = dashed rounded rect.

## Density and readability

- Keep ≤15 nodes per compartment region; split into panels (A/B) when
  larger, and reuse an entity in both panels only as a connector with a
  matching small stub, noted in the change record.
- Node size ≥ label length: width ≈ max(120, 0.62 × chars × font_px).
- Minimum font size 13 px at canvas scale; export PNG at ≥200 dpi.
- Edge labels sit beside their midpoint; never let a label touch an
  unrelated node — move the edge waypoints (`points`) to make room.

## Positioning workflow

1. Draw compartment regions first (from the source's localization claims).
2. Place entities inside the compartment the source states.
3. Order entities by the pathway direction the source states.
4. Add edges; fix crossings with waypoints, not by changing node order.

The renderer connects node borders automatically; you only set x/y (and
optional waypoints). Keep 30+ px between node borders in the same layer.
