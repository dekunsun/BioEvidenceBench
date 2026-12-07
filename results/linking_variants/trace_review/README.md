# Reading sheet: the LLM linker's stated reasons (exploratory)

Built by `python src/make_link_trace_sheet.py` on 2026-12-07 (`DEVIATIONS.md`). No model is called.

The exploratory LLM linker (`src/link_variants.py`, `../REPORT.md`) stores, for each name, the name as
read, the text it was shown, its answer and a one-sentence note. The note is a stated reason, not a
reasoning trace. Nobody had read these notes.

| File | What |
|---|---|
| `link_trace_review.xlsx` | the sheet for the author (instructions in Chinese on its first tab) |
| `link_trace_review_not_correct.csv` | 22 rows: every link not scored correct in the frozen Opus G1 test run, per text version (expert, modern OCR, legacy OCR); the last three are ambiguous in gold and not scored |
| `link_trace_review_correct.csv` | 31 rows: links scored correct on the expert text, to check whether the stated reason is sound |

The tag columns are empty by design: the failure reasons are the author's judgment.

**Delivered 2026-12-07.** `received/2026-12-07_link_trace_review_author.xlsx` (unchanged copy, committed
before counting). The sheet uses the author's own two codes instead of the eight proposed reason columns;
`python src/summarise_link_trace.py` copies them into `link_trace_coded_not_correct.csv` and
`link_trace_coded_correct.csv` and counts them in `SUMMARY.md`. This is failure-mode discovery on 16
scored misses (8 names), not an estimate of frequencies.
