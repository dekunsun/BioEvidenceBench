# Study record and reproducibility guide: the proxy-validity audit

A follow-up study of BioEvidenceBench: how OCR quality metrics, agreement between models and a training reward
relate to the quality of the records they are used to judge. This file records the results, how to reproduce
them, the decisions and corrections that affect them, and how AI assistants were used. Chinese version:
[STUDY_RECORD_zh.md](STUDY_RECORD_zh.md).

**What is public here and what is not.** Public: the testbed's code, gold labels, freeze manifests, prompts and raw
outputs; the analysis scripts of this study, the tables and figures they write, the saved responses of the one
external look-up, the claim-to-evidence matrix and this record. Not yet public: the source files of the submitted
paper. The procedure of the audit is in [AUDIT_PROTOCOL.md](AUDIT_PROTOCOL.md); every analysis decided after the
freeze is logged in [`DEVIATIONS.md`](../../DEVIATIONS.md) before it was run; how the figures are rebuilt is in
[FIGURES.md](FIGURES.md).

Section numbers of the paper cited in the matrix (column `paper_section`) refer to the submitted version.

## 1. Main results (all exploratory unless marked; books never pooled)

As revised on 2026-12-23 after the page-sensitivity analysis and six independent reviews (sections 10
and 11). Ranges in square brackets are page-resampling ranges from exact enumeration, not calibrated
intervals.

| Result | Butler 1907 | Reeve 1849 |
| --- | --- | --- |
| Rank correlation of F1 with median page CER | -0.11 [-0.58, 0.04] | -0.61 [-0.69, 0.00] |
| The same with the mean of page CERs | -0.35 | -0.46 |
| Rank correlation of F1 with exact mention survival | 0.96 [0.83, 0.98] | 1.00 [0.98, 1.00] |
| The same with ligatures folded | 0.90 | 0.86 |
| Paired difference; range when one page is dropped | 0.84 [0.36, 0.97]; 0.59 to 0.87 | 0.38 [0.30, 1.00]; 0.40 to 0.55 |
| Versions under 0.5% CER; of these, under 90% of primary mentions | 4; 3 | none under 1% |
| Versions that keep 90%; of these, rejected at 0.5% | 12; 11 | 13; 13 |
| Uniform-error reference for the four versions, against observed | 0.86 to 0.92, against 0.85 to 0.92 | every version is above its reference |
| Taxon-name mentions of those four, below the reference | 13 to 29 points | not applicable |
| Versions under 0.5% across 63 page subsets | none to eleven; none in 23 subsets | not applicable |
| Passing versions under 90% at 2%: exact; ligatures folded | 7 of 18; 5 of 18 | 4 of 12; 0 of 12 |
| Pre-registered flag: errors inside the flagged set (pre-registered) | 50 of 130 | 75 of 211 |
| Errors with no flag at all (the base rate) | 51 of 131 | 77 of 213 |
| Flagged errors with the same value from the second model | 46 of 50 | 75 of 75 |
| Errors left after a look-up in modern OCR, no second model | 5 (from 46) | 15 (from 75) |

The training study (locked test, one 0.6B model, previously reported): GRPO from the base model
returned its input unchanged in 85 to 93% of late training answers and nearly matched the copy
baseline's pass rate (0.478 and 0.486 for the two seeds, against 0.478 for copying); supervised
fine-tuning repaired 40 to 41% of damaged words.

Not reported in the paper and kept in the repository: the review-order replay and its
figure, the fixed-budget comparison, the linking paragraph, the image-grounding sentence, the
botany sentence, and the table of reward holes.

## 2. Reproducibility guide

### Three levels of reproduction

Success at one level says nothing about the next. What `reproduce.sh` does is level 1 and level 2
for the analyses new to this paper; it is not an end-to-end reproduction.

| | Level 1: result verification | Level 2: analysis reproduction | Level 3: end-to-end reproduction |
| --- | --- | --- | --- |
| What it means | Check the committed results, tables and freeze hashes | Re-run the analyses from saved model outputs and prediction records; recompute statistics; redraw figures | Fetch the raw data again, call OCR and the LLMs, retrain the models, produce every result |
| How far it is implemented | Implemented: three freeze checks, the unit tests, `scripts/claim_matrix.py`, which checks 376 reported values of 42 claims against committed files, `scripts/figures_check.py`, which checks the values plotted in the redrawn figures against the archived records, and the regression tests | Implemented and run for the new analyses (modules A to C, figures 1 to 4). The scripts of the earlier analyses are in `src/` and `rl/` and read saved outputs, but they were not re-run for this paper | Not implemented as one command and not attempted. The steps exist as separate scripts (fetching, run scripts, training) |
| Data needed | The repository | The repository, including saved predictions and raw responses in `results/` | Network sources (BHL, the FineBooks leaderboard, Kanripo), the page images, and the author's gold labels, which are not regenerated |
| Dependencies | `requirements-lock.txt` | `requirements-lock.txt` | The same, plus the training stack in `rl/training/` and provider SDKs |
| Network | No | No (run with the network switched off) | Yes |
| API key | No | No | Yes: Anthropic, Google and OpenRouter (for Mistral OCR) |
| GPU | No | No | Yes, for the training study (the recorded runs used a rented RTX 4090) |
| Cost | US$0 | US$0 | Recorded spend of the original runs: about US$59.26 for LLM calls and US$5.93 for GPU time; the OCR call was paid, amount not recorded |
| Expected randomness | None | Bootstraps and random review orders are seeded; on this machine the tables came out byte-identical to the first run. Other library versions were not tried. Figure files differ in embedded timestamps only | Large: LLM temperature was never set, GRPO training is stochastic (two seeds were run), and hosted OCR and LLM services change |
| What cannot be guaranteed | One claim rests on committed records, not on a table (`D13`); who found which reward hole is from the audit report | That the earlier analyses re-run to the same numbers: not tested here | Exact numbers. A new run would give different model outputs; the saved requests and raw responses are the record of what was measured |

**What `reproduce.sh` covers.** It rebuilds the tables of modules A to C, draws the figures,
runs the sensitivity analyses of sections 9 and 10, the claim matrix check, the check of every number in the
LaTeX source, and the three freeze checks. It does not re-run the pre-registered
analysis (`src/analyze.py`), the Bencao, linking, level-3 or training analyses, any model, any OCR
or any training, and it does not build the paper PDF.

### Measured run

Measured on 2026-12-23 with `bash studies/proxy-validity-audit/reproduce.sh`, run with the network
switched off (`unshare -n`).

| Item | Value |
| --- | --- |
| Python | 3.13.18 for the run measured here; CI runs the same checks on 3.11 |
| Dependencies | `pip install -r requirements-lock.txt` (exact versions; `requirements.txt` has the lower bounds) |
| Operating system | Ubuntu 24.04, x86-64. Other systems were not tried |
| Random seeds | 20261219 for the page bootstrap (2,000 draws in module A, 5,000 in module B); 20261208 for the 200 random review orders, as in the committed replay |
| Run time | 19 seconds on the first measurement. Measured again after the analyses of sections 9 and 10 were added, with the network off: 86 seconds, about 91 CPU-seconds, largest process about 217 MB. Most of the added time is the exact enumeration of page resamples |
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

## 3. Claim-to-evidence matrix and number checks

[`CLAIM_EVIDENCE_MATRIX.csv`](CLAIM_EVIDENCE_MATRIX.csv) has one row for each claim of the paper
(abstract, body, figures, tables, captions, discussion): 42 rows. Each
row gives the paper section, the figure or table, the printed value, numerator and denominator, the
data and split, the evidence tier, the freeze manifest that governs it, the source files, the
analysis script, the output file, the command, how it was verified, a separate entry for the review
of the whole claim, and its limitations.

Two scripts do the checking, and `reproduce.sh` runs both.

- `scripts/claim_matrix.py` writes the matrix and, for 39 rows, recomputes or reads 376 values from
  committed files and compares each with the printed value at the printed precision. It also checks
  that every figure and table of the paper (Figures 1 to 6, Tables 1 to 3 of the submitted version; this check also needs the source) is covered by a row.
- `scripts/paper_numbers.py` reads a manuscript's LaTeX source, extracts every numeric token and requires each to
  occur in a matrix row or on a short allowlist with reasons. It was run on the submitted version before
  submission. The source files of that version are not in this repository, so here the script reports
  "not applicable" and its test is skipped; point `PAPER_TEX` at a source file to run it.

| Verification status | Rows |
| --- | --- |
| Recomputed by script from committed files | 29 |
| Read by script from a committed table (output of a paid or GPU run that was not re-run) | 10 |
| Verified from committed artifacts, not checked by script | 1 |
| Not a quantitative claim | 2 |

**A numeric check is not a review of the claim.** The scripts show that printed numbers equal numbers
in files and that no printed number is without a row. They do not show that a sentence is right:
that its denominator is the one it implies, that its comparison is the one the data support, that a
caption says what the figure shows. That reading is recorded separately in the column
`full_claim_review`, which for every row says: read against the source data by an AI assistant on
2026-12-23; since 2026-12-31 it also records the author's statement of having read the final PDF and accepting its claims, with changes possibly to follow (section 4). Limits of the automatic part: matching is by token, so a
covered "30" is not tied to one sentence; numbers written as words are not extracted; the printed
values in the matrix are entered by hand.

Regression tests (`tests/test_proxy_validity_audit.py`) keep the two denominators of the
threshold audit apart, check that the page subsets are complete, that the interval tables keep four
decimals and use exact enumeration, that every claim check passes, and that the values plotted in the
redrawn figures equal the archived records.

## 4. AI assistance and human oversight

This section records what AI systems did in this project and what the author did. It is separate
from the question of `Co-Authored-By` lines in commit messages, which is a repository convention
and says nothing about authorship of the paper.

**Sources.** Two kinds, kept apart below: (R) what the repository records, with the file; (A) what
the author stated on 2026-12-23, which is not otherwise recorded in the repository. Anything
neither source settles is marked **pending author confirmation** and nothing is inferred for it.

**Assistants.** More than one AI system was used.

- **Claude Code** (R: `CLAUDE.md`; `docs/lessons_learned.md`, section D; `rl/LOG.md`): engineering,
  runs, analyses, figures, drafting. Claude models are also among the models under evaluation.
- **ChatGPT** (A): discussion of the research plan for this paper, academic positioning, criticism
  of the research design, several rounds of abstract revision, mock peer review, part of the
  literature checking, review of the PDF and the figures, and checks of the pre-registration records
  and freeze hashes. It suggested the CER threshold acceptance audit, the leave-one-page-out check
  and the matched review budget comparison, and it recomputed the leave-one-page-out result
  independently from the committed per-page table. The repository holds no transcript of this work;
  `DEVIATIONS.md` (2026-12-22) records two of the suggestions as "an outside read of the draft".
- **An AI assistant used during labelling**, not identified in the repository (R:
  `gold/received/README.md`). Which one: pending author confirmation.
- **Antigravity**: its scope of work is pending author confirmation. The repository's traces are a
  User-Agent string in `skills/gbif-taxonomy-check/scripts/gbif_triage.py` and the facts about the commit
  of 2026-12-08 of that commit; they do not show which tool wrote it.

**Roles.** Five are distinguished: **AI proposed** (an assistant suggested or drafted it),
**author approved** (the author decided on the proposal, in recorded words where a file is
cited), **AI performed** (an assistant did the work under an approved plan), **author performed
independently**, and **author's final responsibility**.

| Activity | AI proposed or performed | Author approved or performed | Source |
| --- | --- | --- | --- |
| Research question development | The split between a domain testbed and a measurement-science study, and the common audit over three pillars, came out of repeated discussion between the author and several AI assistants (A). | The author chose the framing and is responsible for it. The origin of the first research question predates the repository: pending. | A; `BUILD_RECORD.md`, opening paragraph |
| Experimental design | Claude Code drafted the pre-registration, the sample proposal and the RL metrics (R). ChatGPT criticised the design and suggested three analyses of this paper (A). | The author approved hypotheses, thresholds and each freeze in recorded words (R), and decided which suggested analyses to run (R: `DEVIATIONS.md`). Who first proposed each threshold is not recorded. | `PREREGISTRATION.md`; `rl/LOG.md`; `docs/notes/bencao_prereg.md`; A |
| Data preparation | Claude Code wrote and ran fetching, sampling, alignment and splits. In the RL study it audited 100 OCR-to-transcription line pairs. | The author approved each paid run; an approval of the first page sample is not recorded (the freeze she approved contains the split). She checked 30 of those pairs without seeing the assistant's verdicts (27 of 28 independent pairs agreed; the one difference was the assistant's error). | `rl/env/task_b_ocr_repair/build/AUDIT.md`, `AGREEMENT.md` |
| Gold annotation, test pages | None for creating labels, by the labelling records. One locality row on test page 8992643 was added after the author discussed the page with an AI assistant before sending. Claude Code typed the author's later decisions into the working files. | By the labelling records the author labelled on empty templates, and no output of the evaluated models existed for a test page when it was labelled. How she worked while labelling (tools open, references used) is pending author confirmation. | `gold/received/README.md`; `gold/gold_changes_gloria.csv` (35 rows: 24 decisions of the author typed in by the assistant, 7 format changes by the assistant with no new decision, 4 others) |
| Gold annotation, dev pages | The six dev pages were compared with an AI assistant after labelling; model outputs on them were read and used to write guide versions 0.3 and 0.4. | Labelled by the author first; three rows added afterwards on her decision. Not blind. | `ANNOTATION_GUIDE.md`; `gold/gold_changes_gloria.csv` |
| Gold annotation, other cases | Claude Code placed the author's label lists by code and asked back when a string could not be found. | The author made the Bencao labels and the level-3 boxes on pages showing no OCR and no model output. | `DEVIATIONS.md` (2026-12-08, 2026-12-10); `docs/notes/level3_plan.md` |
| Annotation guide | Claude Code drafted the guide and listed the open questions. Several rules were its recommendations. | The author decided each rule. For Bencao rules 11 to 14 she recorded that she adopted the recommendation without her own research, to be revisited with a domain expert. | `ANNOTATION_GUIDE.md` changelog; `GUIDE_ADDENDUM.md`; `docs/notes/bencao_guide.md` |
| Annotation adjudication | Claude Code computed agreement with the second labeller and listed the 23 disagreements in nine groups; the practice was to attach a recommendation to each group. It suggested the PCAS adjudication after model outputs had been seen, and four Bencao dev rows. **The wording of these recommendations is unavailable: it was not kept, and it is not reconstructed here.** | The author decided each group (all 23 kept as labelled), adjudicated open `UNCLEAR` rows on four test pages in the assistant session, and approved the PCAS changes, every one of which moved the gold toward the model's boundary; both versions are reported. | `gold/agreement_adjudication_gloria.csv`; `docs/lessons_learned.md`, section D; `DEVIATIONS.md` (2026-11-20 PCAS row); `gold/gold_changes_bencao_gloria.csv` |
| Access to test labels | Claude Code read the test labels: it archived each delivery, checked offsets, computed agreement and ran the scorer. Its rule forbids checking test labels for omissions or wrong fields unless the labeller asks; no such check on the main test labels is recorded. | — | `CLAUDE.md`, section 2; `gold/LABELLING_README_zh.md` |
| Code implementation | Claude Code wrote the pipeline, scorer, freeze and unseal scripts and the analyses. The commit of 2026-12-08 (goal-directed review replay, its hand-set risk weights, a GBIF skill) carries no assistant trailer: its origin is pending author confirmation. | Whether the author read or reviewed code is pending author confirmation; no code review is recorded. | git history; `DEVIATIONS.md` (2026-12-08) |
| Statistical analysis | Claude Code ran the analyses and logged exploratory ones before running them. ChatGPT recomputed the leave-one-page-out result independently from the committed per-page table (A). | The author approved the plans. Her recorded checks are of outputs (spot checks, error tags). | `DEVIATIONS.md`; `methodology.md`; A |
| Automated testing | Claude Code wrote the unit tests, CI and freeze checks. ChatGPT checked pre-registration records and freeze hashes (A). | — | `tests/`; `.github/workflows/ci.yml`; A |
| Figure generation | Claude Code wrote the figure scripts, which read committed tables. ChatGPT reviewed the PDF and the figures (A). | The author directed the form of the figures. The tool that made the README header illustration is not recorded. | `scripts/fig_*.py`; `README.md`; A |
| Literature review | Claude Code wrote the notes and the reference list and marked what it could not check against a source. ChatGPT did part of the literature checking (A). | Whether the author checked the references herself is pending. | `docs/notes/nhm_*.md`; `adept_repro/NOTES.md`; A |
| Manuscript drafting and editing | Claude Code drafted the technical report, the memo and this paper. ChatGPT took part in several rounds of abstract revision and gave mock peer reviews (A). | The author directed the argument, chose wording at several points and approved the text. Which sentences she wrote herself is not recorded. | `rl/LOG.md`; this branch's history; A |
| Research auditing | Automated probes by Claude Code found reward holes H1 to H3, and its re-score exposed H6. The claim-to-evidence matrix (section 3) was built and checked by Claude Code. | The author's blind review of 30 high-scoring RL answers and her line-by-line reading found H4 and H5. Her review of the scorer-attack set and the source of an external review of the RL metrics are pending author confirmation. | `rl/REWARD_AUDIT.md`; `rl/LOG.md` |
| Final scientific decisions | Many decisions were adoptions of an assistant's recommendation, as noted above; some engineering and analysis choices in the RL log are attributed to the assistant and confirmed by the author afterwards. | Freezes, unsealing, adjudications, what to claim and what to submit are the author's responsibility. | `rl/LOG.md`, "Decided by" column |

**Pre-registered and exploratory work differ here.** For the frozen runs the assistant could not
see test outputs before the gold set was complete and the hashes matched (`src/unseal.py`).
Exploratory analyses were proposed by assistants or by the author after the outputs were open, so
proposals could be shaped by results; that is why they are marked exploratory.

**Statements withdrawn.** Earlier text said the assistant "never created, pre-filled or reviewed
gold labels", that "a person makes every judgment", that the work was built with "an AI coding
assistant" (one), and that "the author made every labelling, adjudication and design decision".
None of these is used any more. What the records support is narrower: by the labelling records the
gold labels were not created or pre-filled by an assistant; assistants proposed analyses and
recommended resolutions; the author decided (no rejection of a recommendation is on record) and is
responsible for the result.

**Unavailable, not to be reconstructed.** The wording of the assistant's recommendations for the 23
disagreements with the second labeller, for each `UNCLEAR` test row, and for the PCAS and Bencao
adjudications was not kept. Only the outcomes and the author's approvals are logged.

**The author's statements of 2026-12-31.** Given in reply to written questions and recorded as given; none was
inferred from the repository.

| Question | The author's answer |
| --- | --- |
| Which assistant the two test pages 8992643 and 8992644 were discussed with before delivery | Does not remember |
| Any AI tool open on the page while labelling alone | No |
| Whether the second labeller said she used no AI assistant | She said so |
| Whether the author read the analysis code | Read the scoring and analysis scripts |
| Whether anything produced with Antigravity (commit of 2026-12-08) is still used in the paper | No |
| Who first generated the build specifications of the study | Mixed (the author and more than one assistant) |

## 5. Sensitivity to the label discussed with an AI assistant

Exploratory; logged in `DEVIATIONS.md` (two entries of 2026-12-23) before the results were written.
Script `scripts/sensitivity_assisted_label.py`, table `tables/sensitivity_assisted_label.csv`,
run by `reproduce.sh`. No frozen file was changed: the gold without the row is written to a
temporary directory outside the repository and scored with the frozen scorer, so every prediction
is matched again and the number of gold mentions changes with the variant. Butler only.

| | Frozen gold | Without the discussed row | Without the two discussed pages |
| --- | --- | --- | --- |
| Butler test pages; primary gold mentions | 7; 137 | 7; 136 | 5; 89 |
| Value F1 on legacy / modern / expert text | 0.597 / 0.952 / 0.982 | 0.599 / 0.956 / 0.985 | 0.682 / 0.972 / 1.000 |
| Pre-registered flag: errors in the flagged set | 50 of 130 (38.5%) | 50 of 130 | 27 of 87 (31.0%) |
| Look-up in modern OCR: errors in the accepted set | 5 of 85 | 5 of 85 | 2 of 62 |
| Share of the error reduction reached by the look-up | 41 of 44 (93%) | 41 of 44 | 23 of 25 (92%) |
| Rank correlation of F1 with page CER | -0.11 [-0.58, 0.04] | the same | -0.22 [-0.56, 0.02] |
| Rank correlation of F1 with mention survival | 0.96 [0.83, 0.98] | the same | 0.90 [0.69, 0.99] |
| Difference of the two correlations (ranges from 2,000 random draws; the paper's exact enumeration gives [0.36, 0.97] for the first) | 0.84 [0.34, 0.97] | the same | 0.68 [0.23, 0.95] |
| Versions under 0.5% CER; of these, keeping under 90% of PRIMARY mentions (137, 136, 89) | 4; 3 | 4; 3 | 8; 0 |
| Of the passing versions, keeping under 90% of TAXON-NAME mentions (43, 43, 25) | 4 | 4 | 5 |
| Versions keeping 90%; of these, rejected by the threshold | 12; 11 | 12; 11 | 19; 11 |
| Taxon-name mentions kept by the passing versions | 23 to 33 of 43 | the same | 18 to 24 of 25 |
| The same with ligatures folded | 29 to 33 of 43 | the same | 18 to 24 of 25 |

What this shows.

- **The row.** No model returned "Sule Skerry Lighthouse (Sutherlandshire)" as one span, so removing
  the row changes no prediction from right to wrong. Only the number of gold mentions changes, and
  F1 moves by 0.002 to 0.004. Every other result is identical.
- **The two pages.** Removing two of seven pages tests dependence on those pages as much as any
  effect of the discussion; by the labelling records the taxon labels on them were the author's own.
  Most results keep their direction. On five pages no version under 0.5% CER keeps under 90% of
  primary mentions, while five of the eight keep under 90% of taxon-name mentions: two statements
  with two denominators (section 6). The threshold still rejects 11 of 19 adequate versions. Section
  6 shows that these two pages are not special: page 8992647 has the same influence.
- **Why.** The taxon-name mentions that the passing versions lose are mostly family and subfamily
  headings printed with a ligature and repeated down those two pages (TURDIDÆ read as TURDIDAE).
  With ligatures folded, the four versions keep 29 to 33 of 43 instead of 23 to 33.
- **Not covered.** The review-order replay was not recomputed (it is not reported in the paper).

## 6. Page composition, matching rule and the uniform-error reference

Exploratory; each analysis was logged in `DEVIATIONS.md` on 2026-12-23 before it was run (five entries).
Scripts `page_sensitivity.py`, `null_model.py`, `reviewer_checks.py`; tables `page_subsets.csv`,
`page_subsets_summary.csv`, `page_influence.csv`, `threshold_per_system.csv`,
`taxon_loss_classes.csv`, `null_model_survival.csv`, `null_model_summary.csv`,
`reviewer_checks.csv`. No model call; frozen gold and scorer unchanged; books never pooled.

**The apparent contradiction.** An earlier report said that without pages 8992643 and 8992644 "8
versions pass 0.5% and 0 keep under 90%", and also that they keep "18 to 24 of 25" taxon-name
mentions (72 to 96%). Both are true and neither was miscomputed. They have different denominators:
the 90% target is on the 89 primary mentions of all five fields; the 18 to 24 counts taxon-name
mentions only, of which there are 25. On those five pages all eight versions keep 91 to 99% of
primary mentions, and five of the eight keep under 90% of taxon-name mentions. The fault was in the
wording, which put the two side by side without naming the denominators. Checked for and not found:
duplicated gold rows, a wrong set of systems (the study uses 24 versions; the source table has three
more that were never run through extraction), a different matching rule between count and rate.
`threshold_per_system.csv` now lists, per system and page set, CER, both denominators, counts and
rates under both matching rules, and pass or fail; a regression test asserts the two statements
together.

**How often each statement holds** over the leave-one, leave-two and leave-three-pages-out subsets
(Butler 63, Reeve 45 with up to two pages left out). The subsets overlap; these are descriptions of
sensitivity, not replications, and support no significance statement.

| Statement | Butler, 0.5% | Butler, 2% | Reeve, 2% |
| --- | --- | --- | --- |
| A passing version keeps under 90% of primary mentions (exact) | 25 of 40; none pass in 23 | 63 of 63 | 44 of 45 |
| The same with ligatures folded | 23 of 40 | 63 of 63 | 0 of 45 |
| A passing version keeps under 90% of taxon-name mentions (exact) | 38 of 40 | 63 of 63 | 28 of 45 |
| The threshold rejects at least half of the adequate versions | 62 of 63 | 3 of 63 | 8 of 45 |
| F1 tracks survival more closely than CER (exact, and folded) | 63 of 63 | the same | 45 of 45 |
| More than a third of flagged legacy-OCR records are wrong | 51 of 63 | the same | 36 of 45 |
| Modern OCR gains at least 0.10 F1 over legacy OCR | 63 of 63 | the same | 45 of 45 |

- **Which pages matter.** In Butler the number of versions under 0.5% depends on the median: leaving
  out any of 8992328, 8992408 or 8992489 leaves no version under 0.5%, and leaving out 8992643,
  8992644 or 8992647 lets six or seven pass. With the mean of page CERs no version is under 0.5% on
  any page set (lowest 0.76%). Pages 8992643, 8992644 and 8992647 carry the ligatured headings and
  have similar influence; the two pages discussed with an AI assistant are not special among them.
- **Reeve.** Two pages hold 134 of the 213 mentions. The shortfall at 2% is entirely "Linnæus" and
  "Linnæan" read with "ae": 17 mentions with a ligature, 12 of them the person name. No taxon-name
  shortfall on all pages; letter-spaced headings ("E B U R N A") are a second layout effect.
- **Ligatures and repeated names in Butler.** 18 of 43 taxon-name mentions are printed with a
  ligature, 6 of 29 distinct names; 17 are five capitalised family and subfamily headings repeated
  before each entry. Of the 65 version-by-mention pairs lost by the four versions under 0.5% (of
  172), 51 are those headings; by class, 19 only spell out the ligature, 4 swap æ and œ, 42 change
  letters. Per version, 4 to 8 of the 29 distinct names have no intact mention. On the 119 mentions
  without a ligature the four keep 96 to 98%.
- **Uniform-error reference.** (1 - page CER) to the power of the mention length, averaged over
  mentions. For the four Butler versions it gives 0.86 to 0.92; they keep 0.85 to 0.92. No passing
  version falls under 90% where the reference expects at least 90%. So for these four the shortfall on
  all mentions is what the page error rates imply. The median is not what implies it: at a uniform
  0.5% an 11-character string survives with probability 0.95. The median hides the worst pages, and
  string length compounds their errors. The reference is not a general account: at 1% and 2% it
  expects more shortfalls than occur (8 and 16 against 5 and 7). What goes beyond it is the
  taxon-name loss (13 to 29 points below) and, in the other direction, rejected versions that keep
  2 to 24 points more than their page CERs imply.
- **Three constructs.** Exact matching measures orthographic fidelity to a diplomatic transcription.
  Taxonomic identity is a second construct: the zoological code admits no ligature in a name (Art.
  27; wording seen only as a search extract, to be checked by the author) and the botanical code
  requires æ to be replaced by ae (Shenzhen Code Art. 60.7, read directly). Usefulness to an
  extractor is a third: gnparser spells the ligature out in its canonical form and flags it. Unicode
  normalisation does not decompose Æ (no decomposition mapping; unlike ﬁ), so folding is an explicit
  choice, and ground-truth guidelines such as OCR-D keep æ as one sign. The paper measured only the
  first construct and says so. Exact matching stays the primary analysis; no rule was chosen for
  giving a more favourable result.
- **Gold strings no version reproduces.** "Emberizinœ" (Butler, page 8992408) and "Turritellœ"
  (Reeve, page 8967281): 0 of 24 versions; the commonest readings are "emberizinae" and
  "turritellæ". Whether the print, the transcription or the OCR is right was not checked, and no
  label was changed. For the author to check against the scans.

## 7. Fixed systems, distinct names and what a lost name loses

Exploratory; logged in `DEVIATIONS.md` on 2026-12-24 before it was run. Scripts `fixed_systems.py` and
`name_resolution.py`; tables `fixed_vs_reselected.csv`, `name_level.csv`, `name_resolution.csv`,
`name_resolution_summary.csv`, `name_resolution_extraction.csv`; saved look-ups in
`results/gbif_readings/`. No model call; frozen gold and scorer unchanged; Butler, 0.5% threshold.

**Two denominators, stated once more.** The 90% target of the threshold audit is on *primary
mentions*: gold mentions of all five fields (137 on the seven Butler test pages, 89 on five).
*Taxon-name mentions* are a subset with their own denominator (43 and 25). "Three of four versions
keep under 90%" is about the first; "23 to 33 of 43" is about the second. The paper now names the
denominator wherever either appears, and Table 2 has them in separate columns.

**Pages against systems.** Removing pages changes the pages and also which versions are under the
threshold. Holding the original four versions fixed separates the two.

| Page set | Versions | Taxon-name mentions kept (exact) | The same, ligatures folded | Under 90% of taxon-name mentions | Under 90% of primary mentions |
| --- | --- | --- | --- | --- | --- |
| All seven pages | the four under 0.5% | 23 to 33 of 43 (53 to 77%) | 67 to 77% | 4 of 4 | 3 of 4 |
| Without 8992643 and 8992644 | the same four | 18 to 21 of 25 (72 to 84%) | 72 to 92% | 4 of 4 | 0 of 4 |
| Without 8992643 and 8992644 | the eight then under 0.5% | 18 to 24 of 25 (72 to 96%) | 72 to 96% | 5 of 8 | 0 of 8 |

So the change of pages moves the range from 53-77% to 72-84% for the same systems; the upper end of
96% comes from four further versions that qualify once those pages are gone. Over all 28 subsets
that leave out one or two pages, the fixed four are all under 90% of taxon-name mentions in 28 (27
with ligatures folded), and at least one is under 90% of primary mentions in 26. The fixed four all
still pass the CER threshold in 18 of the 28 subsets and none of them passes in 10: the threshold
itself is unstable, as section 6 says.

**Mentions against distinct names.** 43 mentions are 29 distinct names. Per version, on all seven
pages:

| Version | Mentions kept | Distinct names with every mention kept | Lost mentions; on the two most affected names |
| --- | --- | --- | --- |
| ovis-ocr2 | 23 of 43 (53%) | 21 of 29 (72%) | 20; 12 |
| qianfan-ocr | 26 of 43 (60%) | 21 of 29 (72%) | 17; 9 |
| unlimited-ocr | 25 of 43 (58%) | 21 of 29 (72%) | 18; 10 |
| unlimited-ocr2 | 33 of 43 (77%) | 24 of 29 (83%) | 10; 7 |

Counted by distinct name the four keep 72 to 83% instead of 53 to 77%, and for each version two
names carry half or more of its lost mentions. The result is dominated by a few repeated headings.

**What a lost mention loses.** The 65 version-by-mention pairs that the four versions lose, read
three ways.

| Orthographic class | Same taxon by GBIF look-up | A different taxon or no match | Not testable |
| --- | --- | --- | --- |
| Ligature spelled out (19) | 17 | 0 | 2 |
| æ and œ interchanged (4) | 0 | 0 | 4 |
| Letters changed (42) | 5 | 11 | 26 |
| All (65) | 22 | 11 | 32 |

- *Orthographic fidelity:* all 65 are losses; that is what exact matching measures.
- *Taxonomic identity,* by a name-only look-up of the gold string and of the OCR reading in the GBIF
  backbone: every ligature spelling that can be tested returns the same taxon (TURDIDAE, MOTACILLIDAE,
  FRINGILLIDAE). Of the changed-letter readings, 5 still resolve to the same taxon by fuzzy match
  and 11 resolve to another taxon or to nothing (TURDIDE, MOTACILLIDA, "Accon galactodes"). 32 cannot
  be tested, because a subfamily is not a rank of the backbone (SYLVIINÆ and FRINGILLINÆ in all their
  readings) or the gold string is an abbreviated genus. A GBIF match is a signal, not proof.
- *The extraction task:* on these four OCR versions the frozen extraction returned 10, 3, 6 and 0
  taxon values that are wrong on exact characters and equal to the gold value once ligatures are
  folded. Counting them as right would move value F1 from 0.825-0.893 to 0.847-0.898. The frozen
  score is not replaced.

So a difference of glyphs is not in itself a loss of scientific information: where it could be tested,
a ligature spelled out kept the taxon. Changed letters are a different matter: more of them lost the
taxon than kept it, and most could not be tested. The paper says this and keeps exact matching as
the primary analysis.

**Two statements over the 28 one- and two-page subsets**, as defined in the code. The subsets share pages (7 leave
out one page, 21 leave out two); they describe sensitivity and are not replications.

| Statement | Definition | Where |
| --- | --- | --- |
| None of the four systems reached 90% in any of the 28 subsets | The four versions under 0.5% median page CER on all seven pages, held fixed; survival of taxon-name mentions (25 to 42 per subset); under 90% for all four in 28 of 28 (they keep 37 to 85%). With ligatures folded one version reaches 92% in one subset. The four remain under the threshold in 18 of the 28 | `tables/fixed_vs_reselected.csv`; matrix row N04 |
| The threshold rejected at least half of qualifying versions in each subset | On each subset, of the versions that keep 90% of primary mentions there (9 to 19), at least half have a median page CER of 0.5% or more there (minimum 9 of 17). Both sets are re-selected on each subset. True in all 28; false in one of the 35 three-page subsets | `tables/page_subsets.csv`, column K3; matrix row N02 |

## 8. Two reference strings

Two reference strings are reproduced by no OCR version: `Emberizinœ` (Butler, page 8992408) and `Turritellœ`
(Reeve, page 8967281). A gold label is a span of the expert transcription, so these are the transcription's
readings. The page scans were fetched and review sheets made (`results/gold_string_check/`, script
`scripts/gold_string_check.py`): whole page, context, the word enlarged, comparison words in the same typeface,
every OCR reading. Both words are italic, and in italic the shape alone does not separate the two ligatures; the
transcription writes `œ` in Latin words that are spelled with `æ`. The author looked at the sheets on 2026-12-31
and could not tell the ligatures apart, so both strings stay as they are and no gold file was changed. A
hypothetical recomputation with both read as `-æ` leaves the reported numbers unchanged except a few that move by
one unit (listed in the README of that folder).

## 9. Definitions

Three definitions that the paper states briefly, with the code they come from.

| Quantity | Definition | Code or protocol |
| --- | --- | --- |
| Matching rule | Value F1 and mention survival compare strings through the same function: Unicode form, case, whitespace, line-end hyphens, Markdown marks and hyphen or quote variants are normalised; a recorded scan reading (`scan_text`) is accepted; no letter is changed, so `œ` is not `æ`. They differ in what is compared: the value the extractor returned, or the gold span's characters in the OCR text at the aligned position | `src/score.py` (`norm_value`), `src/ocr_ladder.py` |
| pass@1 (training study) | For each line, the share of its first four sampled answers with reward 1.0; then the mean over lines. The frozen protocol lists pass@1 under "Diagnostics, not success criteria"; its decisions rest on paired differences in damaged-word repair rate and preservation | `rl/training/analyze_test_7b.py`; `rl/training/configs/TEST_PROTOCOL.md`, section 4 |
| Intervals | Pre-registered F1 gains: 1,000 paired page bootstrap draws. OCR rankings: every multiset of the 7 or 9 test pages, weighted by its multinomial probability, weighted 2.5 and 97.5 percentiles. Verification rules: 5,000 paired page bootstrap draws. Training study: 2,000 paired bootstrap resamples of page blocks | `PREREGISTRATION.md`; `scripts/ocr_ladder_intervals.py`; `scripts/cross_representation.py`; `TEST_PROTOCOL.md` |
