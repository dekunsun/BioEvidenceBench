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

### Three levels of reproduction

Success at one level says nothing about the next. What `reproduce.sh` does is level 1 and level 2
for the analyses new to this paper; it is not an end-to-end reproduction.

| | Level 1: result verification | Level 2: analysis reproduction | Level 3: end-to-end reproduction |
| --- | --- | --- | --- |
| What it means | Check the committed results, tables and freeze hashes | Re-run the analyses from saved model outputs and prediction records; recompute statistics; redraw figures | Fetch the raw data again, call OCR and the LLMs, retrain the models, produce every result |
| How far it is implemented | Implemented: three freeze checks, 211 unit tests, and `scripts/claim_matrix.py`, which checks 287 printed values of 42 claims against committed files | Implemented and run for the new analyses (modules A to C, figures 1 to 4). The scripts of the earlier analyses are in `src/` and `rl/` and read saved outputs, but they were not re-run for this paper | Not implemented as one command and not attempted. The steps exist as separate scripts (fetching, run scripts, training) |
| Data needed | The repository | The repository, including saved predictions and raw responses in `results/` | Network sources (BHL, the FineBooks leaderboard, Kanripo), the page images, and the author's gold labels, which are not regenerated |
| Dependencies | `requirements-lock.txt` | `requirements-lock.txt` | The same, plus the training stack in `rl/training/` and provider SDKs |
| Network | No | No (run with the network switched off) | Yes |
| API key | No | No | Yes: Anthropic, Google and OpenRouter (for Mistral OCR) |
| GPU | No | No | Yes, for the training study (the recorded runs used a rented RTX 4090) |
| Cost | US$0 | US$0 | Recorded spend of the original runs: about US$59.26 for LLM calls and US$5.93 for GPU time; the OCR call was paid, amount not recorded |
| Expected randomness | None | Bootstraps and random review orders are seeded; on this machine the tables came out byte-identical to the first run. Other library versions were not tried. Figure files differ in embedded timestamps only | Large: LLM temperature was never set, GRPO training is stochastic (two seeds were run), and hosted OCR and LLM services change |
| What cannot be guaranteed | Three claims rest on prose in committed reports, not on a table (`M12`, `D13`, `O10` in the matrix) | That the earlier analyses re-run to the same numbers: not tested here | Exact numbers. A new run would give different model outputs; the saved requests and raw responses are the record of what was measured |

**What `reproduce.sh` covers.** It rebuilds the ten tables of modules A to C, draws figures 1 to 4,
runs the claim matrix check and the three freeze checks. It does not re-run the pre-registered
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
paper (abstract, body, figures, tables, discussion): 42 claims. Each row gives the paper section,
the figure or table, the printed value, numerator and denominator, the data and split, the evidence
tier, the freeze manifest that governs it, the source files, the analysis script, the output file,
the command, how it was verified and its limitations.

The matrix is written by `scripts/claim_matrix.py`, which also does the checking: for 39 claims it
recomputes or reads 287 values from committed files and compares each with the value printed in the
paper, at the printed precision. It stops with an error on any mismatch, and `reproduce.sh` runs it.
Three claims have no machine-readable source and are marked "verified from committed artifacts".

| Verification status | Claims |
| --- | --- |
| Recomputed by script from committed files | 24 |
| Read by script from a committed table (output of a paid or GPU run that was not re-run) | 15 |
| Verified from committed artifacts, not checked by script | 3 |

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

## 8. AI assistance and human oversight

This section records what AI systems did in this project and what the author did, from what the
repository shows. It is separate from the question of `Co-Authored-By` lines in commit messages,
which is a repository convention and says nothing about authorship of the paper. Categories:
**AI performed** (the assistant did the work), **AI assisted** (the assistant proposed or drafted,
the author decided), **human performed**, **human reviewed**, **human final responsibility**, and
**unknown** (the repository cannot establish it; listed at the end for the author to confirm).

The only assistant named in a working role in the repository is Claude Code (`CLAUDE.md`;
`docs/lessons_learned.md`, section D; `rl/LOG.md`). Claude models are also among the models under
evaluation. The words "ChatGPT" and "Gemini" occur only in the instruction to the second labeller
not to use an AI assistant; "antigravity" occurs only in a User-Agent string of
`skills/gbif-taxonomy-check/scripts/gbif_triage.py`.

| Activity | Who did what | Evidence |
| --- | --- | --- |
| Research question development | **Unknown** for the origin of the main question: it predates the repository. For this paper, the author supplied the build plans and chose the framing; the assistant compared plans and drafted. | `BUILD_RECORD.md`, opening paragraph; item 9 below |
| Experimental design | **AI assisted.** The assistant drafted the pre-registration, the sample proposal and the RL metrics; the author approved hypotheses, thresholds and the freeze, in recorded words. Who first proposed each threshold is not recorded. | `PREREGISTRATION.md` (decision lines); `rl/LOG.md`; `docs/notes/bencao_prereg.md` |
| Data preparation | **AI performed** (fetching, sampling scripts, alignment, splits), with the author approving the sample and paid runs. In the RL study the assistant audited 100 OCR-to-transcription line pairs; the author checked 30 pairs without seeing its verdicts (27 of 28 independent pairs agreed; the one difference was the assistant's error). | `rl/env/task_b_ocr_repair/build/AUDIT.md`, `AGREEMENT.md` |
| Gold annotation, test pages (Butler, Reeve) | **Human performed.** The author labelled on empty templates; no output of the evaluated models existed for a test page when it was labelled. Two qualifications are on record: one locality row on test page 8992643 was added by the author after she discussed the page with an AI assistant before sending (her version without that row is kept beside it); and the assistant typed the author's later decisions into the working files. The change log for dev and test pages has 35 rows: 24 decisions of the author typed in by the assistant, 7 format changes made by the assistant with no new decision, and 4 others (an observation, an instruction, a scorer change, and the row above). | `gold/received/README.md`; `gold/gold_changes_gloria.csv` |
| Gold annotation, dev pages | **Human performed, then compared with an AI assistant.** The six dev pages are not blind: model outputs on them were read and used to write guide versions 0.3 and 0.4, and three rows were added afterwards on the author's decision. | `ANNOTATION_GUIDE.md`, section 1 and the note on second opinions; `gold/gold_changes_gloria.csv` |
| Gold annotation, other cases | **Human performed.** Bencao labels and level-3 boxes were made on pages showing no OCR and no model output; the assistant placed the author's label lists by code and asked back when a string could not be found. | `DEVIATIONS.md` (2026-12-08, 2026-12-10 rows); `docs/notes/level3_plan.md` |
| Annotation guide | **AI assisted.** The assistant drafted the guide and listed the open questions; the author decided each rule. Several rules were adopted on the assistant's recommendation, and for Bencao rules 11 to 14 the author recorded that she adopted them without her own research, to be revisited with a domain expert. | `ANNOTATION_GUIDE.md` changelog; `GUIDE_ADDENDUM.md`; `docs/notes/bencao_guide.md`, version note |
| Annotation adjudication | **AI assisted; human final decision.** The assistant computed agreement with the second labeller, listed the 23 disagreements in nine groups, and the author decided (all kept as labelled). The working practice was to attach a recommendation to each grouped question; the recommendations themselves are not kept. Open `UNCLEAR` rows on four test pages were adjudicated by the author in the assistant session. The PCAS gold was adjudicated after model outputs had been seen, on the assistant's suggestion, and every change moved the gold toward the model's boundary; both versions are reported. Four Bencao dev rows were decided on the assistant's recommendation. | `gold/agreement_adjudication_gloria.csv`; `docs/lessons_learned.md`, section D; `gold/received/README.md`; `DEVIATIONS.md` (2026-11-20 PCAS row); `gold/gold_changes_bencao_gloria.csv` |
| Access to test labels | The assistant read the test labels: it archived each delivery, checked offsets, computed agreement and ran the scorer. The rule it worked under forbids checking test labels for omissions or wrong fields unless the labeller asks; no such check on the main test labels is recorded. | `CLAUDE.md`, section 2; `gold/LABELLING_README_zh.md` |
| Code implementation | **AI performed.** Pipeline, scorer, freeze and unseal scripts, analyses. One commit (2026-12-08, the goal-directed review replay and a GBIF skill) carries no assistant trailer; who wrote it is **unknown**. No human code review is recorded. | git history; `DEVIATIONS.md` (2026-12-08 row) |
| Statistical analysis | **AI performed** under plans the author approved; exploratory analyses were logged before they were run. The author's recorded checks are of outputs (spot checks, error tags), not of the statistical code. | `DEVIATIONS.md`; `methodology.md` |
| Automated testing | **AI performed** (unit tests, CI, freeze checks). | `tests/`; `.github/workflows/ci.yml` |
| Figure generation | **AI performed** by scripts that read committed tables; the author directed layout. The README header image is a generated concept illustration, marked as such; the tool is **unknown**. | `scripts/fig_*.py`; `README.md` |
| Literature review | **AI performed** the notes and the reference list; statements the assistant could not check against a source are marked unverified in the notes. Whether the author verified the references is **unknown**. | `docs/notes/nhm_*.md`; `adept_repro/NOTES.md` |
| Manuscript drafting and editing | **AI assisted.** The assistant drafted the technical report, the memo and this paper; the author directed the argument, supplied plans and reviews, chose wording at several points and approved the text. Which sentences the author wrote herself is not recorded. | `rl/LOG.md`; this branch's history |
| Research auditing | **Mixed.** Human: blind review of 30 high-scoring RL answers and line-by-line reading, which found reward holes H4 and H5. AI: automated probes (H1 to H3) and the re-score that exposed H6. Two outside reviews were passed on by the author and led to the leave-one-page-out and matched-budget checks; who or what wrote them is **unknown**. | `rl/REWARD_AUDIT.md`; `rl/LOG.md`; `DEVIATIONS.md` (2026-12-22 rows) |
| Final scientific decisions | **Human final responsibility.** Freezes, unsealing, adjudications, what to claim and what to submit are the author's. Many were made by adopting the assistant's recommendation, as noted above; some engineering and analysis choices in the RL log are attributed to the assistant, with the author confirming afterwards. | `rl/LOG.md`, "Decided by" column |

**Pre-registered and exploratory work differ here.** For the frozen runs the assistant could not
see test outputs before the gold set was complete and the hashes matched (`src/unseal.py`).
Exploratory analyses were designed by the author and the assistant after the outputs were open, so
the assistant's proposals could be shaped by results; that is why they are marked exploratory.

**Statements that go further than the record.** Two sentences in earlier text were stronger than
the files support and were corrected on 2026-12-23: the paper said the assistant "never created,
pre-filled or reviewed gold labels", and that "a person makes every judgment". The supported
statements are that the assistant did not create or pre-fill gold labels and did not review test
labels for omissions, and that the author made the labelling and adjudication decisions, some of
them on the assistant's recommendation.

**Candidate disclosure for the paper** (the wording now in `main.tex`):

> The pipeline, analyses and this paper were built with an AI coding assistant from one of the model
> families evaluated. It did not create or pre-fill gold labels. It typed the author's logged
> decisions into label files, computed agreement and scores, and recommended resolutions for some
> disputed rows; the author made every labelling, adjudication and design decision, several of them
> by adopting a recommendation. One test row was added after the author discussed a page with an AI
> assistant.

**Waiting for the author's confirmation.** The repository cannot establish these, and nothing above
assumes an answer.

1. Which AI assistant the author used outside the Claude Code session to compare the dev labels and
   to discuss test pages 8992643 and 8992644, and what was shown to it.
2. Whether Antigravity, ChatGPT or any other AI system was used, and for what (research discussion,
   code, review, manuscript edits). In particular, who or what wrote the commit of 2026-12-08
   (`src/goal_oriented_review_replay.py`, its hand-set risk weights, and the GBIF skill).
3. Who or what wrote the external review of the RL metrics, the outside read of the paper draft,
   and the build plans V3 and V3.1.
4. Whether the author read or reviewed any code, tests or statistical scripts, beyond checking
   outputs.
5. Which parts of the paper, the technical report, the memo and the poster the author wrote or
   edited herself, and whether she checked the references.
6. Whether the second labeller followed the instruction to work without an AI assistant; the
   repository holds the instruction, not a confirmation.
7. How the author worked while labelling alone (references consulted, whether any AI tool was open).
8. The wording of the assistant's recommendations for the 23 disagreements and for each `UNCLEAR`
   test row; only the outcomes and the author's approvals are logged.
9. The origin of the research question and the first design, written in a document outside the
   repository, and the approval of the first page sample.
10. Whether the author completed her review of the expected values in the RL scorer-attack set.
