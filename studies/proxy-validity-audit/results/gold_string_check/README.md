# Two reference strings that no OCR version reproduces: review material

Prepared on 2026-12-24 at the author's request, for the author's decision. Nothing here changes a gold file, a
transcription or a result. The sheets are built by `scripts/gold_string_check.py` (needs the network once for the
scans; not part of `reproduce.sh`).

| | Butler 1907, page 8992408 | Reeve 1849, page 8967281 |
| --- | --- | --- |
| Reference string (expert transcription, and therefore the gold span) | `Emberizinœ` | `Turritellœ` |
| Sheet | [butler_8992408_emberizin.png](butler_8992408_emberizin.png) | [reeve_8967281_turritell.png](reeve_8967281_turritell.png) |
| Text versions that reproduce it, of 27 | 0 | 0 |
| Commonest readings | `Emberizinae` (16), `Emberizina` (5), `Emberizinæ` (2) | `Turritellæ` (13), `Turritella` (8), `Turritelle` (3), `Turritellae` (2) |

All readings: [ocr_readings.csv](ocr_readings.csv). Each sheet shows the whole page, the context, the word
enlarged, and words in the same typeface for comparison. Scans: Biodiversity Heritage Library via the IMPACT
ground-truth set (finebooks/bhl-impact-gt), CC BY 3.0.

## Facts

1. A gold label is a character span of the expert transcription, so these two strings are the transcription's
   reading, not a choice made during labelling. Both words are set in italic.
2. In both books the italic ligature has a round first bowl, and the italic `æ` of a word that must be `æ`
   (Butler: `Alaudidæ`; Reeve: the Latin `sæpissimè`, `sæpè`) looks the same as the ligature in the two words in
   question. In Butler the italic `œ` of `cœlivox` (a name GBIF spells `coelivox`) is also hard to tell from it at
   this resolution. The shape alone does not settle the reading in italic.
3. In the sampled Reeve pages the transcription writes `œ` in these italic words: `lœvibus`, `aperturœ`,
   `spirœ`, `sœpè`, `sœpissimè`, `Achatinœ`, `Turritellœ`; and `æ` in these roman ones: `striæ`, `Naturæ`,
   `Linnæus`. The Latin words are `lævibus`, `aperturæ`, `spiræ`, `sæpe`, `sæpissime`.
4. `-inæ` is the ending of a zoological subfamily name and `-æ` the Latin plural of a name in `-a`
   (`Turritella`, `Turritellæ`); neither word has a form in `-œ`.
5. The gold table already has a column for this case: `scan_text`, the reading of the scan where the
   transcription differs. The survival count (`src/ocr_ladder.py`) accepts either string when it is filled.

## Preliminary reading (the assistant's, not a decision)

Both strings are most likely transcription errors for `Emberizinæ` and `Turritellæ`: the transcribers appear to
have keyed the italic ligature as `œ` throughout. The evidence is linguistic (facts 3 and 4) more than visual
(fact 2). It was not checked against a second copy or edition of either book.

## What the author can decide

- Leave both as they are (the paper's sentence "the reference may be at fault" then stays, with "not checked
  against the scans" replaced by what the author found).
- Record `scan_text` for one or both rows. That is a change to a gold file after the freeze: it needs the
  author's row-by-row decision, an entry in `gold/gold_changes_gloria.csv` and a row in `DEVIATIONS.md`, and the
  frozen results stay the primary analysis.

## Hypothetical sensitivity analysis (not a result)

Computed outside the repository, with no file changed: if both references read `-æ`, the paper's numbers are
unchanged except as follows. Butler: none of the four systems under 0.5% reads `Emberizinæ` exactly, so every
exact-matching number is the same (two other versions would gain one mention); with ligatures folded, "12 of 15"
adequate versions rejected would be "13 of 16". Reeve: 11 versions would gain one mention; taxon-name mentions kept
by the versions under 2% would be 67 to 74 of 74 instead of 67 to 73; the highest value F1 would be 0.986 instead of
0.981. The rank correlations are the same to two decimals except Butler F1 with CER (-0.10 for -0.11). Applying
one correction or both makes no difference to the other book.
