# Proxy-validity audit (exploratory re-analyses)

Scripts and tables for the question "when does a proxy reading stop supporting the decision made
from it?", asked at three stages of the BioEvidenceBench pipeline. Everything here was designed
after the test pages were unsealed and is logged in `DEVIATIONS.md` (2026-12-22): none of it is a
pre-registered result. No script calls a model; each reads committed result files and imports the
project's own scoring functions from `src/`. Books are never pooled. No frozen file is changed.

```bash
pip install -r requirements-lock.txt
python studies/proxy-validity-audit/scripts/ocr_ladder_intervals.py    # module A
python studies/proxy-validity-audit/scripts/cross_representation.py    # module B
python studies/proxy-validity-audit/scripts/review_baselines.py        # module C
python studies/proxy-validity-audit/scripts/fig_ocr_ladder.py          # figure 1
python studies/proxy-validity-audit/scripts/fig_audits.py              # figures 2 to 4 (drawn from the tables and the RL test metrics)
```

| Module | Script | Tables | What it does |
| --- | --- | --- | --- |
| A | `ocr_ladder_intervals.py` | `ocr_ladder_per_page.csv`, `ocr_ladder_intervals.csv`, `ocr_ladder_leave_one_page_out.csv`, `cer_threshold_audit.csv` | Per-page value counts for 24 OCR versions (checked against `results/ocr_ladder/downstream.csv`), page-bootstrap intervals for the rank correlations, and a CER threshold acceptance audit whose rule was written in `DEVIATIONS.md` before it was run |
| B | `cross_representation.py` | `cross_representation.csv`, `cross_representation_differences.csv`, `matched_review_budget.csv` | Errors inside the accepted set when the second reading comes from the same OCR, a modern OCR, the page image, or a plain look-up in the modern OCR text |
| C | `review_baselines.py` | `review_baselines.csv`, `review_pagebag_sensitivity.csv`, `reeve_alignment_candidates.csv` | The review replay of 2026-12-08 against field-first baselines, with two ablations of its dynamic score |

The audit steps as a stand-alone method, with the three cases: [AUDIT_PROTOCOL.md](AUDIT_PROTOCOL.md).
What was built, and how to rebuild it (versions, seeds, run time, inputs): [BUILD_RECORD.md](BUILD_RECORD.md).
Every quantitative claim of the paper with its source, denominator, tier and check: [CLAIM_EVIDENCE_MATRIX.csv](CLAIM_EVIDENCE_MATRIX.csv)
(written and checked by `scripts/claim_matrix.py`). AI assistance and human oversight: BUILD_RECORD.md, section 8.
Sensitivity of the Butler results to the test label that was discussed with an AI assistant: BUILD_RECORD.md, section 9
(`scripts/sensitivity_assisted_label.py`, `tables/sensitivity_assisted_label.csv`).
Page composition, ligature folding and the uniform-error reference, both books: BUILD_RECORD.md, section 10
(`scripts/page_sensitivity.py`, `null_model.py`, `reviewer_checks.py`, `fixed_systems.py`, `name_resolution.py`). Every number in the paper's LaTeX source is
extracted and accounted for by `scripts/paper_numbers.py`; regression tests are in `tests/test_proxy_validity_audit.py`.
The review-order replay (module C) stays here but left the paper on 2026-12-23.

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
