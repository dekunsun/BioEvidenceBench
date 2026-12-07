# The author's reading of the LLM linker's stated reasons (exploratory)

Written by `python src/summarise_link_trace.py` from `received/2026-12-07_link_trace_review_author.xlsx`, the workbook
the author delivered on 2026-12-07 (archived unchanged). Logged in `DEVIATIONS.md`.

**What this is.** Failure-mode discovery on one book, one model and one run per text version:
16 links not scored correct (8 printed names) and 31 links scored correct on the expert text.
It is not an estimate of how often each failure happens; no percentage should be quoted.
The model's note is one stated sentence, not a reasoning trace.

**Who did what** (the author, 2026-12-07): the codes and remarks are the author's own. Before
coding she asked the AI assistant (the same model family as the linker under review) how to fill
the sheet; the three questions of the scheme were the assistant's suggestion, which she adopted,
and for two names (*Paroaria cervicalis*, *Phylloscopus viridanus*) she stated her reading first
and asked how to record it. The assistant filled in no code and no remark.

**Her coding scheme.** Three questions per row: (1) was the printed name read as printed,
recovered, or not recovered; (2) how the answer relates to her gold link, which is the sheet's
outcome column; (3) whether the stated reason rests on the book's own statement, on a statement
about present-day taxonomy, or on both. The eight reason columns the sheet proposed were left empty. On the correct tab the three verdict columns (reason sound / unsound / cannot tell) were left empty, so the soundness of the reasons was not judged.

## Links not scored correct

Coded: 16 rows. Not coded: 6 rows (name not extracted 3, gold ambiguous (not scored) 3).

| Outcome (fact from the scorer) | Rows |
|---|---|
| no link given (abstained) (没有给出链接) | 2 |
| linked to another taxon (链接到另一个分类单元) | 8 |
| right taxon, other rank (只对到上级或下级阶元) | 6 |

| Name code | Rows |
|---|---|
| read as printed (原文一致) | 11 |
| damaged, recovered (成功恢复) | 4 |
| damaged, not recovered (未成功恢复) | 1 |

| Reason basis | Rows |
|---|---|
| the book's statement (作者说法) | 1 |
| present-day taxonomy (现代分类) | 2 |
| both (两者都有) | 13 |

| Outcome | Name code | Reason basis | Rows | Row ids |
|---|---|---|---|---|
| linked to another taxon | read as printed | both | 5 | L03 L04 L05 L06 L07 |
| right taxon, other rank | read as printed | both | 5 | L14 L16 L17 L18 L19 |
| linked to another taxon | damaged, recovered | both | 2 | L08 L15 |
| no link given (abstained) | read as printed | both | 1 | L01 |
| no link given (abstained) | damaged, not recovered | the book's statement | 1 | L02 |
| linked to another taxon | damaged, recovered | present-day taxonomy | 1 | L12 |
| right taxon, other rank | damaged, recovered | present-day taxonomy | 1 | L13 |

### Marker added after delivery

`followed_book_against_present_lists`: the answer follows the book's own taxonomic view where present-day lists differ.
Marked on 1 name(s), 3 rows: *Paroaria cervicalis* (L06 L07 L08).
The other rows were not judged for this marker: blank means not judged, not 'no'. Each mark is a
logged row in `link_trace_changes.csv`.

### Per printed name

| Printed name | Her gold link | Version: model's answer → outcome · name code · reason basis |
|---|---|---|
| *M. minuta* | *Ficedula parva* | modern OCR: (abstained) → no link given (abstained) · read as printed · both<br>legacy OCR: (abstained) → no link given (abstained) · damaged, not recovered · the book's statement |
| *M. leucura* | *Ficedula albicilla* | expert: Ficedula parva → linked to another taxon · read as printed · both<br>modern OCR: Ficedula parva → linked to another taxon · read as printed · both<br>legacy OCR: Ficedula parva → linked to another taxon · read as printed · both |
| *Paroaria cervicalis* | *Paroaria gularis* | expert: Paroaria capitata → linked to another taxon · read as printed · both<br>modern OCR: Paroaria capitata → linked to another taxon · read as printed · both<br>legacy OCR: Paroaria capitata → linked to another taxon · damaged, recovered · both |
| *Phylloscopus tristis* | *Phylloscopus tristis* | legacy OCR: Phylloscopus collybita → linked to another taxon · damaged, recovered · present-day taxonomy |
| *Phylloscopus viridanus* | *Phylloscopus trochiloides* | legacy OCR: Phylloscopus trochiloides viridanus → right taxon, other rank · damaged, recovered · present-day taxonomy |
| *Motacilla melanocephala* | *Motacilla flava* | modern OCR: Motacilla flava feldegg → right taxon, other rank · read as printed · both<br>legacy OCR: Motacilla feldegg → linked to another taxon · damaged, recovered · both |
| *Motacilla beema* | *Motacilla flava* | expert: Motacilla flava beema → right taxon, other rank · read as printed · both<br>modern OCR: Motacilla flava beema → right taxon, other rank · read as printed · both<br>legacy OCR: Motacilla flava beema → right taxon, other rank · read as printed · both |
| *Motacilla cinereocapilla* | *Motacilla flava* | legacy OCR: Motacilla flava cinereocapilla → right taxon, other rank · read as printed · both |

### Check against the sheet's facts

Her name code against the character comparison in the sheet ('read equals printed'): no row disagrees.

## Links scored correct (expert text)

| Reason basis | Rows |
|---|---|
| present-day taxonomy (现代分类) | 17 |
| both (两者都有) | 12 |
| cannot tell (无法判断) | 2 |

| Name code | Rows |
|---|---|
| read as printed (原文一致) | 31 |

Her remarks, one per row, are in `link_trace_coded_not_correct.csv` and
`link_trace_coded_correct.csv` (column `author_remark`), copied as delivered, except 4 change(s) she decided afterwards, each logged in `link_trace_changes.csv`.
