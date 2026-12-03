# IOR/H/375 transcription guide (v0.1, draft defaults for the author to confirm)

> **Paused 2026-12-03** (the author: "手写体暂停"): no page transcribed; see `data/bl/README.md`.

Goal: a **diplomatic** transcription of each test page, close to what is written, so that later the
models' readings can be scored against it and the entity labels can point at exact characters.
The author transcribes alone, from the photograph, without any OCR or model text.

## Rules (defaults; change any of them before the first page is finished)

| # | Case | Rule | Example on the page → typed |
|---|---|---|---|
| 1 | Line breaks | One line of the manuscript = one line typed, in the same order | |
| 2 | Spelling, capitals, punctuation | Exactly as written, errors included; never modernise | `Canabis Sativa Line` stays |
| 3 | Words broken at line end | Type both parts as written, with the mark used (`-`, `=`, `..`) | `ra..` / `mous` |
| 4 | Abbreviations and raised letters | Type the letters in line, no expansion, no markup | `Honble`, `Mr`, `&c`, `Viz` |
| 5 | Long s (ſ) | Type `s` | |
| 6 | `&` | Type `&` | |
| 7 | Word inserted above the line | At the insertion point: `[+word]` | `[+not]` |
| 8 | Struck-through word | `[-word]`; if unreadable `[-?]` | `[-low priced]` |
| 9 | Unsure reading | `[?word]` with your best guess | `[?Doncha]` |
| 10 | Illegible | `[illeg]` (one per word) | |
| 11 | Text in the margin | Its own line where it sits, starting with `[margin]` | `[margin] by Mr Smith` |
| 12 | Catchword (repeat of next page's first word at the bottom right) | Its own last line, starting with `[catch]` | `[catch] Bengal` |
| 13 | Folio / page numbers, archive stamps | Leave out (they are in `page_index.csv`) | |
| 14 | Footnote | Its own line where it sits, as written (keep its mark, e.g. `a.`) | |
| 15 | Blank part of the page | Nothing | |

Entity labels (taxon, person, locality, institution, date, vernacular) come in a **second pass**, after
the transcription is finished and archived, using the main annotation guide's fields. Bengali plant names
(Paat, Bhunghee, Doncha …) are `vernacular`.

## Workflow

1. Open `results/bl/transcribe_test.html` (built by `src/make_bl_transcription_tool.py`; not committed
   because it embeds the photos). Pages: the 27 test pages, in volume order.
2. Type each page; the tool counts the minutes spent on each page.
3. Export → send the file. It is archived unchanged in `gold/received/` and committed before anything
   else is done with it.
4. Suggested start: one Roxburgh page (e.g. IMG_9853, No. 902) to time the work, then decide how many.
