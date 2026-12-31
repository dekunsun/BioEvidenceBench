# Proxy-validity audit

A follow-up study of BioEvidenceBench examining how OCR quality metrics, model agreement and training rewards
relate to downstream scientific data quality: when does a proxy reading stop supporting the decision made from
it? The question is asked at three stages of the pipeline (choosing an OCR system, skipping human review, judging
a trained repair model).

Everything here was designed after the test pages were unsealed and is logged in
[`DEVIATIONS.md`](../../DEVIATIONS.md) before it was run: none of it is a pre-registered result. No script calls a
model; each reads committed result files and imports the project's own scoring functions from `src/`. Books are
never pooled. No frozen file is changed.

## Reproduce

```bash
pip install -r requirements-lock.txt
bash studies/proxy-validity-audit/reproduce.sh     # about two minutes, offline, no model call
python -m pytest -q
```

`reproduce.sh` rebuilds every table and figure from committed files, checks the plotted values of the redrawn
figures against the archived records, checks every reported number against the tables (and writes
`CLAIM_EVIDENCE_MATRIX.csv`), and runs the three freeze checks. What it does not do (re-run OCR, the language
models or training) is set out in [STUDY_RECORD.md](STUDY_RECORD.md), section 2.

## What is here

| Path | What |
| --- | --- |
| [STUDY_RECORD.md](STUDY_RECORD.md) ([中文](STUDY_RECORD_zh.md)) | results, reproducibility guide, AI assistance and human oversight, sensitivity analyses, definitions |
| [AUDIT_PROTOCOL.md](AUDIT_PROTOCOL.md) | the audit steps as a stand-alone method, with the three cases |
| [CLAIM_EVIDENCE_MATRIX.csv](CLAIM_EVIDENCE_MATRIX.csv) | every quantitative claim with its source, denominator, evidence tier, script, output and check |
| [FIGURES.md](FIGURES.md), `figures/` | the figures and how each is rebuilt |
| `scripts/`, `tables/` | analysis scripts and the tables they write |
| `results/gbif_readings/` | saved responses of the one external look-up (GBIF, 2026-12-24) |
| `results/gold_string_check/` | review sheets for two reference strings, from the page scans |
| `results/phase1_raw/` | first-run archive |
| [methodology.md](methodology.md) | method notes |

The source files of the submitted paper are not in this repository.

## Scripts and tables

| Script | Tables | What it does |
| --- | --- | --- |
| `ocr_ladder_intervals.py` | `ocr_ladder_per_page.csv`, `ocr_ladder_intervals.csv`, `ocr_ladder_leave_one_page_out.csv`, `cer_threshold_audit.csv` | Per-page value counts for 24 OCR versions (checked against `results/ocr_ladder/downstream.csv`), exact page-resampling ranges for the rank correlations, and a CER threshold acceptance audit whose rule was written in `DEVIATIONS.md` before it was run |
| `page_sensitivity.py`, `null_model.py`, `reviewer_checks.py` | `page_subsets*.csv`, `page_influence.csv`, `threshold_per_system.csv`, `taxon_loss_classes.csv`, `null_model_*.csv`, `reviewer_checks.csv` | Page subsets, ligature folding, the uniform-error reference and further checks (STUDY_RECORD.md, section 6) |
| `fixed_systems.py`, `name_resolution.py` | `fixed_vs_reselected.csv`, `name_level.csv`, `name_resolution*.csv` | Fixed against re-selected systems, mentions against distinct names, what a lost name loses (section 7) |
| `sensitivity_assisted_label.py` | `sensitivity_assisted_label.csv` | Sensitivity to the test label discussed with an AI assistant (section 5) |
| `cross_representation.py` | `cross_representation.csv`, `cross_representation_differences.csv`, `matched_review_budget.csv` | Errors inside the accepted set when the second reading comes from the same OCR, a modern OCR, the page image, or a plain look-up in the modern OCR text |
| `review_baselines.py` | `review_baselines.csv`, `review_pagebag_sensitivity.csv`, `reeve_alignment_candidates.csv` | The review replay of 2026-12-08 against field-first baselines, with two ablations (not reported in the paper) |
| `figures_data.py`, `figures_plot.py`, `figures_check.py`, `fig_*.py` | `figure_*.csv`, `figure_cases.json` | Figure inputs, drawings and independent arithmetic checks ([FIGURES.md](FIGURES.md)) |
| `claim_matrix.py` | `../CLAIM_EVIDENCE_MATRIX.csv` | Recomputes or reads every reported value and compares it with what the paper reports |
| `paper_numbers.py` | | Accounts for every number in a manuscript's LaTeX source; not applicable here without the source (it says so) |
| `gold_string_check.py` | `results/gold_string_check/` | Review sheets for two reference strings (needs the network once) |

## Reconciliation with the paper plan

The numbers were first computed from the committed files with the scripts above and saved; only
then were they compared with the figures quoted in the paper plan. No method was changed to match.

| Item | This study | Paper plan | Note |
| --- | --- | --- | --- |
| A: correlations, intervals | rho(F1, -CER) 0.112 [-0.037, 0.579] Butler, 0.614 [-0.035, 0.685] Reeve; preservation 0.956 and 0.998; difference 0.844 and 0.384 | 0.110, 0.955, 0.845; same intervals | third-decimal differences |
| A: names lost under 0.5% CER | on the 7 Butler test pages, four versions keep 23-33 of 43 taxon names (53-77%) and 85-92% of all primary mentions | "lose 21-43% of species names" | the plan's figure is on 10 sample pages including development pages (56 taxon mentions); the paper uses test pages only |
| B: accepted-set errors | identical counts in every cell | same | match |
| B: second model on modern OCR, image | -1.40 points [-3.38, 0.00] Butler, -0.88 [-2.78, 0.01] Reeve | -0.70 [-2.32, 0.00], -0.43 [-2.60, 0.07] | the plan's two figures equal this study's "second model on the same modern OCR" row (-0.71, -0.44), not the image row |
| C: k90 budgets | identical in every cell, ablations included | same | match |
| C: Reeve alignment sensitivity | position-free scoring rule, applied by code: 11 Reeve predictions and no Butler prediction change; k90 budgets unchanged (37 / 36 and 63 / 47); fully reviewed scores 0.931 to 0.941 and 0.924 to 0.920 | three-way sensitivity with 0, 10 and 11 predictions re-judged; same budgets for 0 and 11 | the author chose the mechanical rule only (2026-12-22); no prediction was checked against the scans, so none is described as a correct extraction; the 10-prediction variant needs a human choice and was not run |

## Limits

Sixteen test pages; 24 OCR versions that share those pages; the risk weights used in module C
were set by hand after the test outputs had been seen; the cross-representation check changes
input quality as well as representation.
