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
| `link_trace_changes.csv` | changes the author decided after delivery, one row each with her words; applied to the coded CSVs, never to the delivered workbook |

The tag columns are empty by design: the failure reasons are the author's judgment.

**Delivered 2026-12-07.** `received/2026-12-07_link_trace_review_author.xlsx` (unchanged copy, committed
before counting). The author used her own two codes instead of the eight proposed reason columns;
`python src/summarise_link_trace.py` copies them into `link_trace_coded_not_correct.csv` and
`link_trace_coded_correct.csv` and counts them in `SUMMARY.md`. This is failure-mode discovery on 16
scored misses (8 names), not an estimate of frequencies.

Who did what (the author, 2026-12-07, "自己写的，问过你建议"): the codes and remarks are the author's own.
Before coding she asked the AI assistant (the same model family as the linker under review) how to fill the sheet; the three questions of the scheme were the assistant's suggestion, which she adopted, and for two names (*Paroaria cervicalis*, *Phylloscopus viridanus*) she stated her reading first and asked how to record it.
The assistant filled in no code and no remark.
