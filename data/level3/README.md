# Image-level (Level 3) grounding: frozen files and page list

Exploratory study on the 16 test pages; plan in [`docs/notes/level3_plan.md`](../../docs/notes/level3_plan.md),
results in [`results/level3_anchor/`](../../results/level3_anchor/).

- `FREEZE_level3.json`: SHA-256 of the plan, the scorer (`src/level3_score.py`), the quote-anchor matcher
  (`src/anchor_boxes.py`), the gold boxes and the development threshold sweeps, recorded on 2026-12-01 before
  any route ran on the test pages. Check: `python src/level3_score.py verify` (also in CI).
- `pages.csv`: the 22 sample pages with their image path in `finebooks/bhl-impact-gt` (CC BY 3.0) and the
  SHA-256 of the WebP, so the GPU pod and the local scripts use the same scan.

Gold boxes: `gold/received/2026-11-30_gold_boxes_test_gloria.csv` is the author's file as delivered (360
boxes for 350 mentions, drawn on blank scans, 84 minutes). The working copy
`gold/gold_boxes_gloria_test.csv` has the same rows and coordinates; only its `text` column was copied
again from the test gold by offsets, because a spreadsheet had turned three date strings into other values
on the way (`1907` → `Mar-05`, `June 1903` → `1248`, `May 1901` → `487`). No box and no label was changed.
