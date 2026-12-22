# Method notes

**Question.** A reading that orders options usefully (a compass) is often promoted to a reading that
justifies a decision (a certificate). For three such promotions in the BioEvidenceBench pipeline, does
the reading support the decision?

**Audit steps, the same at each stage.** (1) State the target and the decision that depends on it.
(2) Name the proxy reading used in practice. (3) Name the structural reason the proxy could be high
while the target is not. (4) Check against a criterion that does not share that weakness (gold
mentions on scans, a locked test, blind human review). (5) Compare with a simple baseline.

| Stage | Target | Proxy | Criterion | Simple baseline |
| --- | --- | --- | --- | --- |
| Describing an OCR system | names intact enough for a record | median page CER | gold mentions on test pages | share of sampled gold mentions that survive |
| Deciding which records skip review | record is correct | agreement of two models; error-risk rank | frozen scorer outcome per record | look-up in a modern OCR text; target-field-first order |
| Optimising a repair model | damaged words repaired, correct words kept | verifiable line reward, pass@1 | locked test, probes, blind review | copy the input; supervised fine-tuning |

**Evidence tiers.** Pre-registered (frozen in `FREEZE.json` before unsealing), locked test (a later
component with its own frozen plan, run once), exploratory (everything computed in this folder).

**Statistics.** Books are never pooled. Intervals resample test pages within a book (7 for Butler, 9
for Reeve), paired across the systems or strategies compared, with seed 20261219; they are percentile
intervals and are not corrected for multiple comparisons. With 24 OCR versions sharing the same pages,
the rank correlations are descriptive. Thresholds in the CER audit (0.25, 0.5, 1, 2 %) and targets (90,
95, 99 %) are illustrative decision rules, written in `DEVIATIONS.md` before the audit was run.

**Independence of the reproduction.** The paper plan quoted expected values for several of these
numbers. The scripts were written from the definitions and the repository's own functions, their
outputs were saved (`results/phase1_raw/`), and only then compared with the plan (README,
"Reconciliation"). The reproduction was not blind: the person-in-the-loop and the assistant had seen
the plan's values beforehand. No definition was changed after the comparison.

**What is not done here.** No prediction is re-judged by a person. A position-free scoring rule is reported as a mechanical sensitivity check (`tables/review_pagebag_sensitivity.csv`). `tables/reeve_alignment_candidates.csv` lists
Reeve predictions scored wrong whose value equals an unmatched gold mention on the same page; whether
any of them is a correct extraction is for the author to decide against the scans.
