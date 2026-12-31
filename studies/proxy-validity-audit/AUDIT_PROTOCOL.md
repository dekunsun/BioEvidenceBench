# A proxy-validity audit protocol

A proxy is a number that is cheap to compute and stands in for something that is not: a page error
rate for "the names are intact", agreement between two models for "the record is correct", a
verifiable reward for "the text was repaired". A proxy can be a good compass (it tells you which of
two options is better) without being a certificate (it justifies a decision such as accepting an OCR
system, skipping human review or shipping a trained model). This protocol is the set of questions
we asked each time a proxy in this project was about to be used as a certificate.

**Status.** The protocol is an empirical summary of three audits in one document-to-database
pipeline. It has not been validated as a general procedure, and nothing below was tested outside
this pipeline. The paper presents it as a five-column table; steps 6 and 7 here are the paper's
intervals, sensitivity checks and limitations, written as steps of their own.

## The seven steps

| Step | Question to answer in writing | What to produce |
| --- | --- | --- |
| 1. Define the intended decision | What will someone do differently because of this number? | One sentence naming the action and who takes it |
| 2. Specify the target construct | What must be true in the world for that action to be right? | The quantity the decision depends on, in the units of the decision (records, names, repaired words) |
| 3. Identify the observable proxy | What is actually computed, on what input, by what rule? | The metric, its input and its threshold or ordering rule, fixed before the check is run |
| 4. Characterise the validity threats | By what mechanism could the proxy move while the target does not? | A named structural reason, not a general doubt: what the proxy averages over, shares with, or leaves unpenalised |
| 5. Establish criterion evidence and simple baselines | What independent evidence of the target is available, what does the proxy alone already imply, and what is the cheapest thing that would score as well? | A labelled sample or locked test for the target; a reference that converts the proxy to the scale of the decision; a do-nothing or deterministic baseline placed beside the proxy |
| 6. Evaluate uncertainty and sensitivity | How much could the result change with other pages, another matching rule or another aggregation, for the proxy and for the criterion? | Ranges from resampling the unit that was sampled; leave-k-out subsets; the criterion's own choices varied |
| 7. Document the limits of the supported claim | What does the evidence not show? | The evidence tier of each result, what was not run, and the claims that are not being made |

Three habits made the steps usable in practice.

- **Write steps 1 to 3 before looking at the outcome.** Each new analysis here was entered in
  [`DEVIATIONS.md`](../../DEVIATIONS.md) before it was run, with its thresholds.
- **Keep evidence tiers apart.** Every result below is marked *pre-registered* (plan, gold set,
  prompt and scorer hashed before the test outputs were opened), *locked test* (protocol frozen
  before scoring, in a study outside the main pre-registration) or *exploratory* (designed after
  the test outputs had been seen).
- **Report units separately when they are confounded.** The two books differ in both subject and
  OCR quality, so no number is pooled across them.

## Case 1. Describing: page error rate as an acceptance test for OCR

| Step | In this case |
| --- | --- |
| 1. Decision | Accept an OCR system for a digitisation project |
| 2. Target | The names, places and dates that become database fields are intact in the OCR text |
| 3. Proxy | Median page character error rate (CER) under a threshold |
| 4. Threat | A per-character average is read as a per-record guarantee; a record depends on a few strings set in italics, small capitals and ligatures |
| 5. Criterion and baseline | The share of gold mentions on the test pages whose characters survive OCR, for 24 OCR versions run through the frozen extraction condition; a uniform-error reference, (1 - CER) to the power of the mention length, as the baseline that says what the proxy alone implies |
| 6. Uncertainty and sensitivity | Exact enumeration of page resamples; every leave-one, leave-two and leave-three-pages-out subset; mean in place of median page CER; ligatures folded; span-overlap F1 in place of value F1; mentions and distinct names counted separately; the original passing systems held fixed beside the systems re-selected on each subset; a name-only look-up of gold string and OCR reading |
| 7. Limits | 7 and 9 test pages; 24 versions that share those pages; overlapping subsets; thresholds and the 90% target chosen after outputs were seen; only orthographic fidelity is measured; two gold strings that no OCR version reproduces are not settled by the scans (the italic ligatures look alike) |

**What the audit found (exploratory).**

- *As a compass.* CER was weak in Butler and moderate in Reeve: rank correlation with extraction F1 of
  -0.11 [-0.58, 0.04] and -0.61 [-0.69, 0.00] (page-resampling ranges, not calibrated intervals), and
  -0.35 and -0.46 with the mean instead of the median of page CERs. Exact mention survival ordered
  the systems almost exactly (0.96 and 1.00), largely by construction: value F1 and survival share
  the exact-character rule. Span-overlap F1 followed CER, not survival.
- *As a certificate.* At 0.5% in Butler the threshold erred both ways: three of the four passing
  versions keep under 90% of the 137 primary mentions, and 11 of the 12 versions that keep 90% are rejected. The
  uniform-error reference predicts 0.86 to 0.92 for those four, and they keep 0.85 to 0.92: the
  shortfall on primary mentions is what a per-character rate implies for 11-character strings.
  Taxon-name mentions fall 13 to 29 points below the reference.
- *The criterion is a proxy too.* Across 63 page subsets the number of versions under 0.5% ranges
  from none to eleven. With ligatures folded, Reeve's shortfall at 2% disappears in every subset
  (it is "Linnæus" read as "Linnaeus"). Of 65 taxon-name mentions lost by the four Butler versions,
  51 are five capitalised headings printed with a ligature, three of them repeated before each entry.
- *Taxon names, a second denominator.* The 90% target is on primary mentions (137). Taxon-name
  mentions are a subset (43, or 29 distinct names). The four versions keep 53 to 77% of them; with
  the same four held fixed and the two pages richest in ligatured headings removed, 72 to 84% of 25
  (the removal most favourable to them; 37 to 85% over the 28 subsets that leave out one or two
  pages), and the eight versions then under the threshold keep 72 to 96%. Counted by distinct name
  each version keeps every mention of 72 to 83% of the names.
- *What a lost mention loses.* Three constructs are kept apart: orthographic fidelity (all 65 lost),
  taxonomic identity (a GBIF name-only look-up returns the same taxon in 22 cases, a different one
  or none in 11, and cannot test 32; these are 24 distinct string pairs, and the ligature cases are
  three family names), and the extraction score (value F1 0.83-0.89 would be 0.85-0.90 with a
  spelled-out ligature counted as correct). A difference of glyphs is not treated as a loss of
  scientific information unless the look-up shows one.

Tables: `tables/ocr_ladder_intervals.csv`, `ocr_ladder_leave_one_page_out.csv`,
`cer_threshold_audit.csv`, `threshold_per_system.csv`, `page_subsets.csv`,
`page_subsets_summary.csv`, `null_model_survival.csv`, `taxon_loss_classes.csv`,
`reviewer_checks.csv`, `fixed_vs_reselected.csv`, `name_level.csv`, `name_resolution.csv`,
`name_resolution_summary.csv`, `name_resolution_extraction.csv`.

## Case 2. Deciding: agreement between two models as a reason to skip review

| Step | In this case |
| --- | --- |
| 1. Decision | Accept an extracted record without human review |
| 2. Target | The record's value is correct against the page |
| 3. Proxy | A second model extracts an overlapping span of the same field, and the quote and type checks pass |
| 4. Threat | Both models slice their values from the same damaged text, and neither may correct it, so their agreement measures the text |
| 5. Criterion and baseline | The gold outcome of each record; the base error rate with no flag; a look-up of the value in a better OCR text of the same page, with no second model |
| 6. Uncertainty and sensitivity | Paired page-resampling ranges; the falsifier named in the frozen plan (are flagged errors shared by both models?); how many flagged errors sit on mentions damaged in the legacy OCR |
| 7. Limits | Under verbatim extraction the result follows from the design and says nothing about agreement in general; the look-up and the scorer both compare strings, and modern OCR is close to the expert text |

**What the audit found.** *Pre-registered:* the flag covered 130 of 131 legacy-OCR records in Butler
and 211 of 213 in Reeve, so too few records were left unflagged for the planned comparison. A flag
that accepts nearly everything cannot discriminate: the 50 and 75 errors inside it are the base
error rate (51 of 131 and 77 of 213). *Exploratory:* 46 of the 50 and all 75 carry the same value in
the second model's output, and 46 and 59 sit on a gold mention that is not intact in the legacy OCR.
A second model reading modern OCR left 2 and 14 errors in the accepted set; a look-up with no model
left 5 and 15, removing 41 of the 44 and 60 of the 61 errors that the second model removed. Tables:
`tables/cross_representation.csv`, `cross_representation_differences.csv`, `reviewer_checks.csv`.

A review-order replay (which records to review first) was part of an earlier draft. It stays in the
repository (`scripts/review_baselines.py`, `tables/review_baselines.csv`) and is no longer in the
paper: its risk weights are undocumented constants, and it is not an audit of a proxy.

## Case 3. Optimising: a verifiable reward as a training signal

| Step | In this case |
| --- | --- |
| 1. Decision | Use reinforcement learning with this reward to train an OCR-repair model, and read its pass rate as progress |
| 2. Target | Damaged words are repaired and correct words are left alone |
| 3. Proxy | A word-level reward against the expert transcription; pass@1, the share of lines returned fully correct |
| 4. Threat | Copying is never penalised: a clean line copied unchanged passes, and a damaged line copied unchanged never scores below zero |
| 5. Criterion and baseline | A locked test that reports words repaired beside pass@1; a copy-the-input baseline; supervised fine-tuning; automated probes and a blind human review of high-scoring answers |
| 6. Uncertainty and sensitivity | Two seeds; an unseen book in another language; a revised reward applied to the 193,040 saved test answers without retraining |
| 7. Limits | One 0.6B model and one reward family; the safe-floor explanation was not tested by retraining with a copy penalty; the revised reward has not been reviewed by a person |

**What the audit found (locked test).** Judged by pass@1, GRPO from the base model looks like
progress: 0.376 to 0.478 and 0.486 in-book. The copy baseline scores 0.478 while repairing nothing.
In the last 50 training steps 93% and 85% of the two seeds' answers were copies of the input, and
the share of damaged words repaired was 0.006 and 0.034, against 0.399 and 0.410 for supervised
fine-tuning. The scorer audit found six weaknesses: three through automated probes, two only
through a person reading answers, and one through the re-score (exploratory). No trained model was
found exploiting the scoring loopholes; the safe floor is an incentive, not a loophole. Sources:
`rl/training/results_test/metrics.csv`, [`docs/rl_results.md`](../../docs/rl_results.md).

## What the three cases have in common

They do not show one pattern of a good compass that fails as a certificate. CER was a middling
compass; agreement was never tested as one; the reward failed as both. What they share is narrower:
in each case the proxy was computed on something other than what the decision depends on
(characters instead of strings; a second reading of the same damaged text; lines passed instead of
words repaired), and a cheap check exposed it (a uniform-error reference with a sample of gold
mentions, a look-up in another representation, a copy baseline with a small blind review).

One lesson came from auditing the audit. The criterion of case 1, exact mention survival, moved
with the pages sampled, with ligature folding and with noise in the reference. A criterion needs
the same seven steps as the proxy it is meant to check.

## Using the protocol elsewhere

The steps are written to be answered in a few sentences each before a result is read. We have not
applied them outside this pipeline. A reader who does should expect step 4 to be the hard one: the
threat has to be a mechanism specific enough to suggest the check in step 5.

The paper is in [`submissions/aims2027/paper/`](../../submissions/aims2027/paper/); how to rebuild
every table is in [`BUILD_RECORD.md`](BUILD_RECORD.md), section 6.
