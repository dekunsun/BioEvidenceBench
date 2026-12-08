# Stage 6 Goal-Oriented Human Review Replay (Exploratory)

Offline sequential replay on frozen Opus G1 test-page outputs (`Butler 1907` and `Reeve 1849` reported per book, never pooled). Zero gold labels are visible to any ranking policy prior to review selection.

## 1. Legacy OCR Extraction Review: Downstream Scientific Targets

| book   | target                          |   total_preds |   f1_unreviewed_k0 |   f1_ceiling_kN |   f1_at_20pct_random |   f1_at_20pct_error_risk |   f1_at_20pct_goal_directed | reviews_for_90pct_gain_random   | reviews_for_90pct_gain_error_risk   | reviews_for_90pct_gain_goal_directed   |   budget_saving_vs_error_risk | auto_stop_k   |   f1_at_auto_stop |
|:-------|:--------------------------------|--------------:|-------------------:|----------------:|---------------------:|-------------------------:|----------------------------:|:--------------------------------|:------------------------------------|:---------------------------------------|------------------------------:|:--------------|------------------:|
| Butler | Taxon Checklist F1              |           131 |              0.242 |           0.964 |                0.4   |                    0.54  |                       0.814 | 119 (91%)                       | 46 (35%)                            | 29 (22%)                               |                         0.37  | 37 (28%)      |             0.964 |
| Butler | Page (Taxon x Locality) Pair F1 |           131 |              0.217 |           0.884 |                0.345 |                    0.518 |                       0.768 | 120 (92%)                       | 70 (53%)                            | 38 (29%)                               |                         0.457 | 80 (61%)      |             0.884 |
| Reeve  | Taxon Checklist F1              |           213 |              0.491 |           0.931 |                0.574 |                    0.874 |                       0.931 | 192 (90%)                       | 44 (21%)                            | 36 (17%)                               |                         0.182 | 54 (25%)      |             0.92  |
| Reeve  | Page (Taxon x Locality) Pair F1 |           213 |              0.436 |           0.924 |                0.514 |                    0.718 |                       0.856 | 196 (92%)                       | 105 (49%)                           | 47 (22%)                               |                         0.552 | 75 (35%)      |             0.907 |

## 2. Modern OCR (`dots.mocr`) Stage-4 Linking Review with Whole-Book (682-Page) Fan-Out (Butler)

- Distinct extracted resolved taxon queries: **24** (representing **117** taxon mentions across the 682-page whole-book run).
- Unreviewed whole-book weighted link recall (`expanded` GBIF lookup): **0.652**.
- Distinct link reviews needed to recover **90%** of missing whole-book links: **20/24 (83%)** under **Goal-directed (Synonym Risk × Book Fan-out)** vs. **18/24 (75%)** under **GBIF Confidence-only (Error-risk)**.

Figure: `results/goal_oriented_review/goal_oriented_review_curves.png`.