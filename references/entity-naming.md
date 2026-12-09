# Entity naming rules

Goal: each drawn entity is one biological object with one canonical name, so
no two entities collapse into one and no one entity splits into two.

## Gene vs protein

- **Gene**: italic label. **Protein**: upright (roman) label.
- Human gene symbol: uppercase italic (e.g. *EGFR*); human protein: same
  symbol roman (EGFR). Mouse/rat: gene = first letter capitalized, rest
  lowercase, italic (*Egfr*); protein = all caps roman (EGFR).
- If the source does not state the species, do not guess: record
  `"species": "unknown"` and keep the source's own capitalization.
- If the source uses one symbol for both gene and protein of the same name,
  draw ONE entity and note in `notes`: `"symbol denotes gene and protein in
  source"`.

## Complexes and families

- A named complex (e.g. "AP-1", "NF-κB") is ONE entity of kind `complex`,
  shape hexagon; list members in `members` when the source states them.
- A family or group used as a single actor (e.g. "MAPKs", "Bcl-2 family")
  is ONE entity only if the source treats it as one; otherwise draw the
  specific members the source names. Never silently expand a family into
  unmentioned members.
- Do not merge two entities that share a name but different IDs (e.g. two
  isoforms): keep both, disambiguate with `canonical_id` or a source-visible
  qualifier in `display`.

## Synonyms and old names

- Use the symbol the source uses as `display`; put a well-known synonym in
  `notes` (e.g. `display: "RELA"`, `notes: "also p65"`).
- If the source mixes synonyms for one object, pick the most specific name,
  and write the mapping in `provenance.md`.

## Canonical IDs

- Fill `canonical_id` only when the source itself gives an identifier (HGNC,
  UniProt, Entrez, GO). Do not invent identifiers from memory.

## Cell types, organelles, compartments

- `cell` = a cell type or cell population (e.g. "Treg cell"); `organelle` =
  mitochondria, ER, lysosome...; `compartment` = a drawn region (plasma
  membrane, cytoplasm, nucleus, extracellular space). Compartments are NOT
  entities: they carry no evidence of their own but are placed to match the
  source's stated localization.
- Localization claims ("X localizes to the nucleus") are statements about an
  entity: put the entity in that compartment and quote the sentence in the
  entity's evidence.

## What to do when a name is ambiguous

1. Check context in the same paragraph (species, cell type, isoform).
2. If still ambiguous, draw one entity with `notes` describing the
   ambiguity, and list it in `uncertainties` in `result.json`.
3. Never pick silently between two readings.
