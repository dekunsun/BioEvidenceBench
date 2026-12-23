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
| 5. Establish criterion evidence and simple baselines | What independent evidence of the target is available, and what is the cheapest thing that would score as well? | A labelled sample or locked test for the target; a do-nothing or deterministic baseline placed beside the proxy |
| 6. Evaluate uncertainty and sensitivity | How much could the result change with other pages, another scoring rule or a different budget? | Intervals from resampling the unit that was sampled; leave-one-out; the comparison repeated at matched cost |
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
| 4. Threat | A page average weights every character equally; a record depends on a few strings set in italics, small capitals and ligatures |
| 5. Criterion and baseline | The share of gold mentions on the test pages whose characters survive OCR, for 24 OCR versions run through the frozen extraction condition |
| 6. Uncertainty and sensitivity | Page-bootstrap intervals (2,000 draws); each test page dropped in turn; thresholds of 0.25, 0.5, 1 and 2% against targets of 90, 95 and 99% |
| 7. Limits | 7 and 9 test pages; 24 versions that share those pages; thresholds are illustrative; mention survival needs gold labels and is partly definitional for verbatim extraction |

**What the audit found (exploratory).** As a compass, CER was weak in Butler and moderate in Reeve:
rank correlation with extraction F1 of -0.11 [-0.58, 0.04] and -0.61 [-0.69, 0.04], both intervals
including zero. Mention survival ordered the systems almost exactly (0.96 [0.83, 0.98] and 1.00
[0.98, 1.00]); the paired difference stayed positive whichever page was dropped. As a certificate,
CER failed in both directions: in Butler, four versions pass a 0.5% threshold, three of them keep
under 90% of mentions and they keep 23 to 33 of the 43 taxon-name mentions, while the same threshold
rejects 11 of the 12 versions that do keep 90%. In Reeve no version is under 1%, although 13 keep
90%. Tables: `tables/ocr_ladder_intervals.csv`, `tables/ocr_ladder_leave_one_page_out.csv`,
`tables/cer_threshold_audit.csv`.

## Case 2. Deciding: agreement between two models as a reason to skip review

| Step | In this case |
| --- | --- |
| 1. Decision | Accept an extracted record without human review, or decide which records to review first |
| 2. Target | The record's value is correct against the page |
| 3. Proxy | A second model extracts an overlapping span of the same field, and the quote and type checks pass |
| 4. Threat | Both models slice their values from the same damaged text, so their agreement can measure the text |
| 5. Criterion and baseline | The gold outcome of each record; a look-up of the value in a better OCR text of the same page, with no second model |
| 6. Uncertainty and sensitivity | Paired page-bootstrap intervals (5,000 draws); the same comparison at a fixed number of reviews; a second, position-free scoring rule |
| 7. Limits | Modern OCR improves the input as well as changing the representation; the check and the scorer both compare strings; review counts are simulated, with hand-set risk weights |

**What the audit found.** *Pre-registered:* the flag covered 130 of 131 legacy-OCR records in Butler
and 211 of 213 in Reeve, so too few records were left unflagged for the planned comparison; the
flagged sets contained 50 errors in Butler and 75 in Reeve. *Exploratory:* a second model reading
the same legacy OCR left 46 and 75 errors in the accepted set; a second model reading modern OCR
left 2 and 14. The look-up with no model left 5 and 15, which is 93% and 98% of that reduction. At
a fixed budget of 30 reviews, routing by the same-OCR second model is expected to find 14.1 and 12.0
errors (random: 11.7 and 10.8) and each cross-representation check 30 and 30. Under the
position-free rule 11 Reeve predictions and no Butler prediction change, and the review budgets do
not. Tables: `tables/cross_representation.csv`, `tables/cross_representation_differences.csv`,
`tables/matched_review_budget.csv`, `tables/review_baselines.csv`,
`tables/review_pagebag_sensitivity.csv`.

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

In each case the proxy was computed on something other than what the decision depends on: all
characters instead of the needed strings; a second reading of the same damaged text; lines passed
instead of words repaired. In each case a cheap check exposed the gap: a sample of gold mentions, a
look-up in a different representation, a do-nothing baseline with a small blind review. None of the
three proxies was useless. Each still helped to order options inside the project.

## Using the protocol elsewhere

The steps are written to be answered in a few sentences each before a result is read. We have not
applied them outside this pipeline. A reader who does should expect step 4 to be the hard one: the
threat has to be a mechanism specific enough to suggest the check in step 5.

The paper is in [`submissions/aims2027/paper/`](../../submissions/aims2027/paper/); how to rebuild
every table is in [`BUILD_RECORD.md`](BUILD_RECORD.md), section 6.
