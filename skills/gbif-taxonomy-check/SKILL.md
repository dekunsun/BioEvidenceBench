---
name: gbif-taxonomy-check
description: >
  Deterministic taxonomic authority verification, page-context genus
  abbreviation expansion, and goal-oriented review risk triage against the GBIF
  Species Backbone API. Use when curating historical or modern biodiversity
  literature datasets (such as alongside Dataset Curator) to distinguish clean
  accepted species from historical synonyms, homonyms, higher-rank partial
  matches, and OCR-damaged binomials, ranked by corpus fan-out.
metadata:
  publisher: bioevidencebench
  version: "0.1.0"
---

# GBIF Taxonomy Check & Goal-Oriented Triage Skill

Deterministic Stage-4 / Stage-6 verification skill built from
`BioEvidenceBench` findings (`E4`: plain lookup loses 14/34 historical bird
names at linking vs. 0 before linking) and adapted to the
`google-deepmind/science-skills` (`agentskills.io` + PEP 723 `uv run`) format.

## Prerequisites

1. **`uv`**: Ensure `uv` is installed and on `PATH`.
2. **Attribution**: GBIF Backbone Taxonomy queries use the public REST API
   (`https://api.gbif.org/v1/species/match`, CC0 / CC BY 4.0 attribution per
   source checklist).

## Core Rules

1. **Deterministic API First**: Never guess GBIF `usageKey` or modern accepted
   binomials from LLM parametric memory alone. Run `scripts/gbif_triage.py`.
2. **Exact Match != Correct Taxon on Historical Text**: In 19th- and early
   20th-century monographs, GBIF `matchType == "EXACT"` with
   `status == "SYNONYM"` or subspecies rank frequently maps to a split/lumped
   modern taxon (e.g., *Motacilla melanocephala* or *Munia atricapilla*). Keep
   `SYNONYM` matches flagged for goal-oriented review when corpus fan-out is
   high.
3. **Rank Review Queue by `link_risk * fan_out`**: Prioritize unexpanded
   genus abbreviations, `HIGHERRANK` binomials, `NONE`/`FUZZY` matches, and
   high-fan-out historical synonyms before redundant `EXACT + ACCEPTED` rows.

## CLI Usage

```bash
# Triage a CSV of extracted taxon mentions (columns: value, optional page_id)
uv run skills/gbif-taxonomy-check/scripts/gbif_triage.py \
  --input mentions.csv \
  --column value \
  --kingdom Animalia \
  --output triaged_taxa.json
```
