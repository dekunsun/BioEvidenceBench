# Build record and reproducibility guide: the proxy-validity audit and the AIMS 2027 paper

What was actually built for the paper "Compasses Are Not Certificates: Auditing Proxy Metrics in
Scientific AI Pipelines", in the order it was done, and where it departs from the build plans the
author supplied (called V3 and V3.1 below). Chinese version: [BUILD_RECORD_zh.md](BUILD_RECORD_zh.md).

## 1. Fixed constraints

| Item | Value | Source |
| --- | --- | --- |
| Venue | Conference on AI Measurement Science, Stanford, 26 January 2027 | conference page |
| Deadline | 4 January 2027, 11:59 PM PST | conference page |
| Format | 4 to 8 pages, COLM template, single blind, unlimited references, non-archival | conference page |
| Template mode | `preprint` (shows the author); the default header is kept | conference page; the author, 2026-12-22 |
| New model calls | none (US$0) | every script reads committed files |
| Frozen files | unchanged; the three freeze checks pass | `reproduce.sh` |

## 2. What was done, in order

1. **Snapshots.** Tags `deep-matters-2026` (`2ccad6f`) and `pre-aims-2027` (`c10bf94`) mark the
   repository as presented at Deep Matters 2026 and before this study. They are historical markers,
   not research freezes.
2. **Branch** `study/proxy-validity-audit`, started from `c10bf94`. `main` is untouched.
3. **Deviation entries first.** Each new analysis was written into `DEVIATIONS.md` before it was run
   (three entries dated 2026-12-22).
4. **Module A** (`scripts/ocr_ladder_intervals.py`): per-page value counts for 24 OCR versions, checked
   against the committed table; page-bootstrap intervals; leave-one-page-out; CER threshold audit.
5. **Module B** (`scripts/cross_representation.py`): accepted-set errors by source of the second
   reading, a look-up baseline with no second model, and a matched review budget.
6. **Module C** (`scripts/review_baselines.py`): field-first baselines and two ablations for the review
   replay; a position-free scoring rule as a mechanical sensitivity check.
7. **Paper** (`submissions/aims2027/paper/`): 9 pages, references from page 8; four figures, four tables.
8. **Form text** (`submissions/aims2027/OPENREVIEW_METADATA.md`) and the **ledger of what was shown
   when** (`docs/RESEARCH_EVOLUTION.md`).
9. **Checks.** `bash studies/proxy-validity-audit/reproduce.sh` rebuilds every table and the figure
   and runs the three freeze checks; `pytest -q` passes (211 tests).

## 3. Main results (all exploratory unless marked; books never pooled)

| Result | Butler 1907 | Reeve 1849 |
| --- | --- | --- |
| Rank correlation of F1 with page CER | -0.11, interval [-0.58, 0.04] | -0.61, interval [-0.69, 0.04] |
| Rank correlation of F1 with gold-mention preservation | 0.96 [0.83, 0.98] | 1.00 [0.98, 1.00] |
| Paired difference; range when one page is dropped | 0.84; 0.59 to 0.87 | 0.38; 0.40 to 0.55 |
| OCR versions under 0.5% CER; of these, keeping under 90% of mentions | 4; 3 | none under 1% |
| Taxon-name mentions kept by those four versions | 23 to 33 of 43 | not applicable |
| Pre-registered agreement flag: errors inside the flagged set | 50 of 130 | 75 of 211 |
| Errors left after a look-up in modern OCR, no second model | 5 (from 46) | 15 (from 75) |
| Errors found with 30 reviews: random / same-OCR second model / cross-representation | 11.7 / 14.1 / 30 | 10.8 / 12.0 / 30 |
| Reviews to close 90% of the gap, taxon checklist: field-plus-risk / dynamic queue | 29 / 29 | 37 / 36 |
| Same, taxon and locality pairs | 47 / 38 | 63 / 47 |

The training study (locked test, one 0.6B model): GRPO from the base model returned its input
unchanged in 85 to 93% of late training answers and nearly matched the copy baseline's pass rate (0.478 and
0.486 for the two seeds, against 0.478 for copying); supervised
fine-tuning repaired 40 to 41% of damaged words.

## 4. Where the build departs from the plans

| Plan said | What was done | Why |
| --- | --- | --- |
| Override the page header | Template default kept | the author's decision |
| Tag `pre-aims-v3-integration` | Existing tag `pre-aims-2027` kept | same commit, already public |
| "Lose 21 to 43% of species names" | Test pages only: 10 to 20 of 43 taxon-name mentions lost | the plan's figure included development pages |
| Second model on the image changes the error rate by -0.70 / -0.43 points | -1.40 / -0.88 points | the plan's figures belong to another row |
| "CER shows no reliable association" | CER orders systems weakly in Butler and moderately in Reeve | -0.61 is not no association |
| Variance inequality and equilibrium terms | Left out | no such model was fitted |
| Re-judge 10 or 11 Reeve predictions | Mechanical position-free rule only | the author's decision; no item was checked against the scans |
| Blind reproduction | Not blind | the plan's values had been seen; first-run outputs are archived in `results/phase1_raw/` |

## 5. Open items

- The exploratory results rest on the same 16 test pages and need a fresh test set.
- The conference page states no policy on previously presented work; the paper discloses the earlier
  poster and the public technical report, data and code in its first section.
- Submission on OpenReview is done by the author; the tag `aims-2027-submission` is set afterwards.

## 6. Reproducibility guide

Measured on 2026-12-23 with `bash studies/proxy-validity-audit/reproduce.sh`, run with the network
switched off (`unshare -n`).

| Item | Value |
| --- | --- |
| Python | 3.13.18 for the run measured here; CI runs the same checks on 3.11 |
| Dependencies | `pip install -r requirements-lock.txt` (exact versions; `requirements.txt` has the lower bounds) |
| Operating system | Ubuntu 24.04, x86-64. Other systems were not tried |
| Random seeds | 20261219 for the page bootstrap (2,000 draws in module A, 5,000 in module B); 20261208 for the 200 random review orders, as in the committed replay |
| Run time | 19 seconds for the whole script, the three freeze checks included |
| CPU and memory | 4 virtual CPUs and 15 GB were available; about 22 CPU-seconds were used and the largest process peaked near 210 MB. No GPU |
| Network | none needed once the dependencies are installed; the run above passed with no network |
| Cost | US$0; no model is called |

**What each analysis reads.** Everything is a committed file.

| Analysis | Reads | Needs saved model outputs |
| --- | --- | --- |
| Module A, OCR ladder | `results/ocr_ladder/*.csv`, `results/review_signals/predictions.csv`, the run `20261120-ocrladder3`, `results/mistral_ocr_openrouter/raw/*.json`, test gold | yes: scored predictions of the frozen extraction on 24 OCR versions, and one saved OCR response per page |
| Module B, cross-representation | `results/analysis_test_main/rq4_flags.csv`, the second-model prediction tables, modern OCR page texts, test gold | yes: predictions of both models |
| Module C, review order | the prediction table of the committed replay (`src/goal_oriented_review_replay.py`), test gold | yes: predictions of the primary model |
| Figure 4, training study | `rl/training/results_test/metrics.csv` | no: a committed table of test metrics |
| Freeze checks | the frozen files and their hashes | no |

**What cannot be regenerated at zero cost.** The scripts start from saved outputs; they do not produce them.

- The LLM extraction runs. Spend across all runs is estimated at US$59.26 from saved token counts
  (`docs/eval_settings.md`). Temperature was never set, so a new run would not return the same text;
  the saved requests and raw responses in each `results/<run_id>/` are the record.
- The commercial OCR reading (Mistral OCR through OpenRouter) was a paid call; its raw responses are committed.
- The training study: about US$5.93 of GPU time (`docs/rl_results.md`).
- The 22 public OCR outputs come from the FineBooks leaderboard and the legacy OCR from BHL. Fetching
  them again needs the network but no payment; the tables derived from them are committed.
