# British Library case: IOR/H/375 (Roxburgh Album), handwritten, exploratory

Photographs taken by the author in the British Library reading room on 2026-11-28 (48 photos,
IMG_9830–9879; 9863 and 9871 do not exist in the set). Separate from the two printed books and the
本草綱目 case; reported on its own. Status: **paused 2026-12-03 (the author: "手写体暂停"); no page transcribed, no model run.** The author
found the hand hard to read; a reliable reference needs someone trained in eighteenth-century English
hands. Test pages stay sealed: no model reads them until a reference transcription exists.

- **The photographs are not in this repository and are not published.** Reuse permission from the
  British Library has not been confirmed. Originals (HEIC, with GPS and capture-time metadata) are kept
  privately outside git (`data/cache/bl/originals/`, ignored). Anything shown publicly later must have
  its metadata removed first.
- `page_index.csv`: one row per photo with its SHA-256 (computed on the originals as received in five
  zip files on 2026-11-30), part, document, kind (`text` / `non_text`), the folio or page number seen on
  the leaf (as written, not inferred), and a one-line description. 48 photos: 41 text pages,
  7 non-text (3 spines, 3 library notices, 1 blank leaf with blind embossing).
- `split.csv`: dev/test split (seed 20261130, about one third of each document to dev, by page):
  14 dev, 27 test. Confirmed by the author unchanged on 2026-11-30 ("按这个划分，开始转录"). Test pages
  are transcribed and labelled by the author alone, before any model sees them.
- Orientation: HEIC rotation is stored in the file and applied by the reader (pillow-heif); no page
  needs manual rotation.
- The botanical watercolours and drawings once in this volume were removed to the APAC Prints and
  Drawings Collections (library notice in each part); the text still refers to them ("Fig. 1 …").

Documents: Pt 1 contents list; 1793 draft letter (Soon, Paat); 1799 Bengal Public Consultations and
Marine Board minute (George Sinclair). Pt 2 Roxburgh's report No. 2 (1794; Nos. 901–904: *Corchorus
olitorius*, *C. capsularis*, *C. fuscus*, *Aeschynomene cannabina*, with Bengali names); No. 3 title;
George Sinclair's handwritten *Essay on … Hemp and Flax* (copy of a book printed in Edinburgh, 1797).
Pt 3 1800 Examiner's Office file and 1798 Public Letter (spice plants, Prince of Wales Island,
Gomuto tree).

Order before any model run: author confirms the split → transcribes and labels test pages alone →
deliveries archived in `gold/received/` → plan and scorer frozen → models run once.
