# Figures of the proxy-validity audit

| File in `figures/` | Shows | Drawn by | From |
| --- | --- | --- | --- |
| `paper_overview.pdf` | the three decision checks, one headline pair each | `scripts/figures_plot.py` | `tables/figure_ocr.csv`, `figure_review.csv`, `figure_training.csv` |
| `paper_cases.pdf` | two words on the Butler scans: a shared OCR error and a transcription error | `scripts/figures_plot.py` | `tables/figure_cases.json` and two page scans |
| `paper_ocr.pdf` | extraction F1 against median page CER and against mention survival, 24 OCR versions per book | `scripts/figures_plot.py` | `tables/figure_ocr.csv` |
| `fig5_taxon_names.pdf` | taxon names kept by four OCR versions under three readings; lost names by name look-up | `scripts/fig_taxon_names.py` | `tables/threshold_per_system.csv`, `name_level.csv`, `name_resolution.csv` |
| `paper_review.pdf` | six acceptance rules: records sent to review against errors accepted | `scripts/figures_plot.py` | `tables/figure_review.csv` |
| `paper_training.pdf` | line repair: pass@1 and repair rates against the copy baseline | `scripts/figures_plot.py` | `tables/figure_training.csv` |
| `fig1_ocr_ladder.pdf`, `fig2_cross_representation.pdf`, `fig4_reward_training.pdf` | earlier drawings of the OCR, review and training results, with counts on the points | `scripts/fig_ocr_ladder.py`, `scripts/fig_audits.py` | `tables/ocr_ladder_*.csv`, `cross_representation.csv`, `rl/training/results_test/metrics.csv` |

## Rebuilding

From the repository root, with Python 3.11+ and `requirements-lock.txt` installed:

    python studies/proxy-validity-audit/scripts/figures_data.py    # rebuilds tables/figure_*.csv and figure_cases.json
    python studies/proxy-validity-audit/scripts/figures_plot.py    # draws figures/paper_*.pdf
    python studies/proxy-validity-audit/scripts/figures_check.py   # independent arithmetic checks

`figures_check.py` runs offline and is part of `reproduce.sh`. `figures_plot.py` needs the two page scans for
`paper_cases.pdf`: it fetches them (curl) from the FineBooks IMPACT set, or reads `<PageID>.webp` from the folder
named by `SCAN_CACHE`; the SHA-256 must match `data/level3/pages.csv`. No model is re-run by any of these.

## Data provenance

- The 24-version comparison and the alternative review rules are exploratory. Their inputs are archived outputs
  and frozen score records. The thresholds are retrospective.
- The OCR scatter uses per-prediction outcomes from `results/review_signals`, the frozen scorer on the last
  version, and page CER and mention rows from `results/ocr_ladder`. The reconstruction helper verifies the hashes
  of the Mistral texts and writes its text cache. Repeated coordinates have proportional area. The sign of CER in
  the interval table is reversed for comparison with the plotted CER.
- Both crops are from FineBooks IMPACT scans of BHL pages (CC BY 3.0). Labels come from the test gold, the observed
  agreement records and separate model output. The second example uses the page text, not a truncated alignment
  substring.
- The review analysis uses the original clean and type gates, primary fields, the frozen flag, one-to-one
  normalised matches and the look-up in the modern text. The random reference is E × (1 − reviewed / N), where E
  is the original error count. See `tables/figure_review.csv` for overlapping points.
- The locked repair test uses the first four archived scores per item, the original v1.3 scoring for copying, and
  both seeds. The overview uses seed 1. Each rate is a fraction; the repair denominators are damaged words.
- The independent checks compare all 48 OCR summaries with archived page counts and individual mentions, four rank
  correlations with the interval table, 12 review outcomes with the six-rule table and 16 training rows with the
  locked metrics. For the 14 rows that are not the copy baseline an independent loop sums 28,000 saved answer
  scores. This checks aggregation, not the validity of the frozen scorer itself.
