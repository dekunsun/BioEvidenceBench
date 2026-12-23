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
9. **Claim matrix, three reproduction levels and AI disclosure** (sections 6 to 8 below), added on 2026-12-23 at the author's request.
10. **Checks.** `bash studies/proxy-validity-audit/reproduce.sh` rebuilds every table and the figure
   and runs the three freeze checks; `pytest -q` passes (211 tests).

## 3. Main results (all exploratory unless marked; books never pooled)

| Result | Butler 1907 | Reeve 1849 |
| --- | --- | --- |
| Rank correlation of F1 with page CER | -0.11, interval [-0.58, 0.04] | -0.61, interval [-0.68, 0.03] |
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

### Three levels of reproduction

Success at one level says nothing about the next. What `reproduce.sh` does is level 1 and level 2
for the analyses new to this paper; it is not an end-to-end reproduction.

| | Level 1: result verification | Level 2: analysis reproduction | Level 3: end-to-end reproduction |
| --- | --- | --- | --- |
| What it means | Check the committed results, tables and freeze hashes | Re-run the analyses from saved model outputs and prediction records; recompute statistics; redraw figures | Fetch the raw data again, call OCR and the LLMs, retrain the models, produce every result |
| How far it is implemented | Implemented: three freeze checks, 211 unit tests, and `scripts/claim_matrix.py`, which checks 313 printed values of 49 claims against committed files | Implemented and run for the new analyses (modules A to C, figures 1 to 4). The scripts of the earlier analyses are in `src/` and `rl/` and read saved outputs, but they were not re-run for this paper | Not implemented as one command and not attempted. The steps exist as separate scripts (fetching, run scripts, training) |
| Data needed | The repository | The repository, including saved predictions and raw responses in `results/` | Network sources (BHL, the FineBooks leaderboard, Kanripo), the page images, and the author's gold labels, which are not regenerated |
| Dependencies | `requirements-lock.txt` | `requirements-lock.txt` | The same, plus the training stack in `rl/training/` and provider SDKs |
| Network | No | No (run with the network switched off) | Yes |
| API key | No | No | Yes: Anthropic, Google and OpenRouter (for Mistral OCR) |
| GPU | No | No | Yes, for the training study (the recorded runs used a rented RTX 4090) |
| Cost | US$0 | US$0 | Recorded spend of the original runs: about US$59.26 for LLM calls and US$5.93 for GPU time; the OCR call was paid, amount not recorded |
| Expected randomness | None | Bootstraps and random review orders are seeded; on this machine the tables came out byte-identical to the first run. Other library versions were not tried. Figure files differ in embedded timestamps only | Large: LLM temperature was never set, GRPO training is stochastic (two seeds were run), and hosted OCR and LLM services change |
| What cannot be guaranteed | Four claims rest on prose in committed reports, not on a table (`M12`, `D13`, `O10`, `O13` in the matrix) | That the earlier analyses re-run to the same numbers: not tested here | Exact numbers. A new run would give different model outputs; the saved requests and raw responses are the record of what was measured |

**What `reproduce.sh` covers.** It rebuilds the ten tables of modules A to C, draws figures 1 to 4,
runs the sensitivity analysis of section 9, the claim matrix check and the three freeze checks. It does not re-run the pre-registered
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
| Run time | 19 seconds for the whole script, the three freeze checks included. The claim matrix check was added afterwards and takes about 2 seconds more |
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

## 7. Claim-to-evidence matrix

[`CLAIM_EVIDENCE_MATRIX.csv`](CLAIM_EVIDENCE_MATRIX.csv) has one row for each quantitative claim of the
paper (abstract, body, figures, tables, captions, discussion): 49 claims. Each row gives the paper section,
the figure or table, the printed value, numerator and denominator, the data and split, the evidence
tier, the freeze manifest that governs it, the source files, the analysis script, the output file,
the command, how it was verified and its limitations.

The matrix is written by `scripts/claim_matrix.py`, which also does the checking: for 44 claims it
recomputes or reads 313 values from committed files and compares each with the value printed in the
paper, at the printed precision. It stops with an error on any mismatch, and `reproduce.sh` runs it.
Four claims have no machine-readable source and are marked "verified from committed artifacts"; one
row (the protocol table) is not a quantitative claim. The script also checks that every figure and
table of the paper (Figures 1 to 4, Tables 1 to 4) is covered by at least one claim.

**A numeric check is not a review of the claim.** The script shows that a printed number equals a
number in a file. It does not show that the sentence around the number is right: that the
denominator is the one the sentence implies, that the comparison is the one the data support, that a
caption says what the figure shows. That reading was done separately and is recorded in the column
`full_claim_review`. For every row it currently says the same thing: read against the source data
by an AI assistant on 2026-12-23, not yet reviewed by the author. The printed values in the matrix
are entered by hand from the paper; the script does not parse the paper's text.

| Verification status | Claims |
| --- | --- |
| Recomputed by script from committed files | 28 |
| Read by script from a committed table (output of a paid or GPU run that was not re-run) | 16 |
| Verified from committed artifacts, not checked by script | 4 |
| Not a quantitative claim | 1 |

Distinctions the matrix keeps apart:

- **Span overlap and exact value.** The pre-registered flag (`D01`, `D02`) asks whether a second
  model extracted an overlapping span of the same field. Rules 3 to 6 of the cross-representation
  analysis (`D03`) ask for the same value.
- **Mentions and unique names.** The 43 in "23 to 33 of 43" (`M08`) are taxon-name mentions on the
  Butler test pages; they are 29 unique names.
- **The 93% and 98%** (`D05`). Numerator: errors removed by the look-up (41; 60). Denominator:
  errors removed by a second model reading modern OCR (44; 61). Both are measured against the
  second model reading the same legacy OCR, not against "no check".
- **Simulated reviews and working time.** Every review count (`D08`, `D10`, `D11`) is a simulated
  count; no person's time was measured.
- **Training log and locked test.** The 85 to 93% of copied answers (`O02`) comes from sampled
  answers during training. The locked-test evidence is the pass rate and the repair rate (`O03`,
  `O04`).
- **Which freeze governs what.** `FREEZE.json` for the main pre-registration; the Bencao freeze and
  frozen plan for the manuscript case; the level-3 freeze for the gold boxes; `TEST_PROTOCOL.md`
  for the training study; none for exploratory rows, which cite their `DEVIATIONS.md` date.
- **Earlier results and new analyses.** The tier column separates "reported before this paper"
  from "new in this paper".

**Corrections that came out of building the matrix** (2026-12-23). Each was a statement in the paper
that the committed files did not support as printed; the files were not changed.

| Claim | Was printed | Now printed | Why |
| --- | --- | --- | --- |
| `M08` | 54 to 77% of taxon-name mentions | 53 to 77% | 23 of 43 is 53.5% |
| `M10` | recall minus survival, median +0.014 (-0.007 to +0.044) | survival minus recall, median 0.025 in Butler and 0.010 in Reeve, with their ranges | the sign was reversed and the two books were counted together |
| `D09` | 96% against 40% | 93% and 98% against 63% and 25% | the two books were counted together |
| `O08` | "confirmed hacking rate" 2.2% and 3.4% | rate of candidates | only 30 candidates were reviewed by a person |
| `X01` | (no qualifier) | "after model outputs had been seen" | the conventions were adjudicated after the outputs were open |
| `T02` | (no qualifier) | "over the five pages together" | the agreement figures are counted across both books |
| `M04`, `M06` | Reeve CER interval [-0.69, 0.04]; Butler difference [0.35, 0.97] | [-0.68, 0.03]; [0.34, 0.97] | two decimals were printed from values already rounded to three (0.3449, 0.0347, 0.6846); the tables now keep four |
| `M12` | "about 8%" of repaired values become wrong readings | "some" | no committed table holds the count |
| `O11` | Figure 4: "500 test lines per book" | 500 in-book lines (100 from each of five books) and 500 lines of an unseen book | found by the author |
| `O12` | repair "fell below the untrained model in one seed" | 0.0056 and 0.0335 against 0.0365 | found by the author; both seeds are below |
| section 5 | "statistical screening ... and human review found different problems here" | automated probes and human reading; statistical screening was not run | no statistical screening was done in this study |

## 8. AI assistance and human oversight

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
- **Antigravity**: its scope of work is pending author confirmation. The repository's only trace is
  a User-Agent string in `skills/gbif-taxonomy-check/scripts/gbif_triage.py`.

**Roles.** Five are distinguished: **AI proposed** (an assistant suggested or drafted it),
**author approved** (the author accepted or rejected the proposal, in recorded words where a file is
cited), **AI performed** (an assistant did the work under an approved plan), **author performed
independently**, and **author's final responsibility**.

| Activity | AI proposed or performed | Author approved or performed | Source |
| --- | --- | --- | --- |
| Research question development | The split between a domain testbed and a measurement-science study, and the common audit over three pillars, came out of repeated discussion between the author and several AI assistants (A). | The author chose the framing and is responsible for it. The origin of the first research question predates the repository: pending. | A; `BUILD_RECORD.md`, opening paragraph |
| Experimental design | Claude Code drafted the pre-registration, the sample proposal and the RL metrics (R). ChatGPT criticised the design and suggested three analyses of this paper (A). | The author approved hypotheses, thresholds and each freeze in recorded words (R), and decided which suggested analyses to run (R: `DEVIATIONS.md`). Who first proposed each threshold is not recorded. | `PREREGISTRATION.md`; `rl/LOG.md`; `docs/notes/bencao_prereg.md`; A |
| Data preparation | Claude Code wrote and ran fetching, sampling, alignment and splits. In the RL study it audited 100 OCR-to-transcription line pairs. | The author approved the sample and each paid run, and checked 30 of those pairs without seeing the assistant's verdicts (27 of 28 independent pairs agreed; the one difference was the assistant's error). | `rl/env/task_b_ocr_repair/build/AUDIT.md`, `AGREEMENT.md` |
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
| Research auditing | Automated probes by Claude Code found reward holes H1 to H3, and its re-score exposed H6. The claim-to-evidence matrix (section 7) was built and checked by Claude Code. | The author's blind review of 30 high-scoring RL answers and her line-by-line reading found H4 and H5. Her review of the scorer-attack set and the source of an external review of the RL metrics are pending author confirmation. | `rl/REWARD_AUDIT.md`; `rl/LOG.md` |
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
recommended resolutions; the author approved or rejected them and is responsible for the result.

**Disclosure text now in the paper** (limitation 8):

> AI assistants were used throughout: a coding assistant from one of the evaluated model families
> wrote the pipeline, analyses and figures and drafted text, and an assistant from another provider
> criticised the design, reviewed drafts and recomputed one check. Assistants proposed several
> analyses and recommended resolutions for some disputed labels; the author approved or rejected
> each and is responsible for the labels and the claims. By the labelling records, gold labels were
> made by the author, not created or pre-filled by an assistant; one test row was added after the
> author discussed a page with an AI assistant.

**Pending author confirmation.** Nothing above assumes an answer to these.

1. The scope of Antigravity's work.
2. Which tool first generated the build plans V3 and V3.1.
3. The origin of the code committed on 2026-12-08 (`src/goal_oriented_review_replay.py`, its
   hand-set risk weights, and the GBIF skill).
4. The original labelling process: which AI assistant was used to compare the dev labels and to
   discuss test pages 8992643 and 8992644, what was shown to it, and how the author worked while
   labelling alone.
5. Whether the author read or reviewed code, tests or statistical scripts herself.
6. Whether the second labeller used an AI assistant; the repository holds the instruction not to,
   not a confirmation.
7. The reward audit: whether the author completed her review of the expected values in the RL
   scorer-attack set, and who or what wrote the external review of the RL metrics.
8. Which parts of the paper, the technical report, the memo and the poster the author wrote or
   edited herself, and whether she checked the references herself.
9. The origin of the first research question and design (a document outside the repository) and the
   approval of the first page sample.

**Unavailable, not to be reconstructed.** The wording of the assistant's recommendations for the 23
disagreements with the second labeller, for each `UNCLEAR` test row, and for the PCAS and Bencao
adjudications was not kept. Only the outcomes and the author's approvals are logged.

## 9. Sensitivity to the label discussed with an AI assistant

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
| Difference of the two correlations | 0.84 [0.34, 0.97] | the same | 0.68 [0.23, 0.95] |
| Versions under 0.5% CER; of these, keeping under 90% of mentions | 4; 3 | 4; 3 | 8; 0 |
| Versions keeping 90%; of these, rejected by the threshold | 12; 11 | 12; 11 | 19; 11 |
| Taxon-name mentions kept by the passing versions | 23 to 33 of 43 | the same | 18 to 24 of 25 |
| The same with ligatures folded | 29 to 33 of 43 | the same | 18 to 24 of 25 |

What this shows.

- **The row.** No model returned "Sule Skerry Lighthouse (Sutherlandshire)" as one span, so removing
  the row changes no prediction from right to wrong. Only the number of gold mentions changes, and
  F1 moves by 0.002 to 0.004. Every other result is identical.
- **The two pages.** Removing two of seven pages tests dependence on those pages as much as any
  effect of the discussion; by the labelling records the taxon labels on them were the author's own.
  Most results keep their direction. One does not: on five pages no version under 0.5% CER keeps
  under 90% of mentions. The Butler finding that a CER threshold accepts inadequate OCR rests on
  these two pages. The other half holds: the threshold still rejects 11 of 19 adequate versions.
- **Why.** The taxon-name mentions that the passing versions lose are mostly family and subfamily
  headings printed with a ligature and repeated down those two pages (TURDIDÆ read as TURDIDAE).
  With ligatures folded, the four versions keep 29 to 33 of 43 instead of 23 to 33.
- **Not covered.** The review-order replay was not recomputed, and the paper's abstract still
  states the seven-page result; limitation 9 of the paper states the dependence.
