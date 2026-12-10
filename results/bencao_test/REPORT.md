# Bencao gangmu test set: results

Written by `python src/bencao_test_run.py report`. 8 half-leaves, 183 gold rows (3 need an expert and are optional in scoring). Scored once with the frozen
scorer (`data/bencao/FREEZE_bencao.json`); plan and thresholds in `docs/notes/bencao_prereg.md`.

## Hypotheses

| | Statement | Observed | Verdict |
|---|---|---|---|
| H1 | value F1 on the scan-verified reference ≥ 0.90 | 0.943 [0.907, 0.978] | **not falsified** |
| H2 | order of the three OCR texts by names intact = order by value F1, and Opus OCR highest | names intact: claude_opus 0.928 > paddleocr 0.728 > claude_haiku 0.711; value F1: claude_opus 0.883 > paddleocr 0.723 > claude_haiku 0.672 | **not falsified** |
| H3 | Opus OCR: names intact after folding − letter for letter ≥ 5 points | 0.950 − 0.928 = 2.2 points | **falsified** |
| H4 | normalised forms are a larger share of Haiku's lost names than of PaddleOCR's, and PaddleOCR loses more names to reading order | normalised share of lost names: Haiku 15/81 = 0.19, PaddleOCR 10/56 = 0.18; lost to reading order: PaddleOCR 13, Haiku 31 | **falsified** |
| H5 | invalid quotes ≤ 1% of quotes on every text | verified_plain 0/202; claude_opus 1/198; claude_haiku 4/187; paddleocr 0/165 | **falsified** |

H2 compares three systems on 8 half-leaves: descriptive, not a significance test. It is scored as
written in the frozen plan (strict order). Noted on 2026-12-07, before any test output existed: on the six dev
pages the two orders already differ for Haiku OCR and PaddleOCR (names intact 0.694 and 0.684, value F1 0.683
and 0.720), so a one-point difference between those two can decide H2.

## Value F1 (primary fields, exact forms) and names intact

| Text | Names intact | after folding | Value F1 | 95% interval (half-leaves resampled) | folded value F1 |
|---|---|---|---|---|---|
| verified_plain | 1.000 | 1.000 | 0.943 | [0.907, 0.978] | 0.943 |
| claude_opus | 0.928 | 0.950 | 0.883 | [0.833, 0.917] | 0.905 |
| claude_haiku | 0.711 | 0.794 | 0.672 | [0.562, 0.758] | 0.753 |
| paddleocr | 0.728 | 0.794 | 0.723 | [0.575, 0.825] | 0.793 |

Per half-leaf value F1: verified_plain: 036-46b:0.83 036-20a:0.95 036-10a:1.00 036-15b:1.00 037-42b:0.95 037-9a:0.91 037-3b:1.00 037-26b:0.94; claude_opus: 036-46b:0.82 036-20a:0.94 036-10a:0.78 036-15b:0.80 037-42b:0.90 037-9a:0.91 037-3b:0.94 037-26b:0.81; claude_haiku: 036-46b:0.63 036-20a:0.82 036-10a:0.40 036-15b:0.22 037-42b:0.61 037-9a:0.70 037-3b:0.78 037-26b:0.81; paddleocr: 036-46b:0.76 036-20a:0.79 036-10a:0.40 036-15b:0.00 037-42b:0.81 037-9a:0.75 037-3b:0.94 037-26b:0.52

## Per volume

| Text | all | 卷十二上 | 卷十二下 |
|---|---|---|---|
| verified_plain | 0.943 | 0.936 | 0.948 |
| claude_opus | 0.883 | 0.857 | 0.902 |
| claude_haiku | 0.672 | 0.622 | 0.710 |
| paddleocr | 0.723 | 0.638 | 0.782 |

## Why names were lost in each OCR text

| Text | intact | normalised_form | found_elsewhere | split_or_reordered | missing | misread | total |
|---|---|---|---|---|---|---|---|
| claude_opus | 167 | 4 | 0 | 0 | 0 | 9 | 180 |
| claude_haiku | 99 | 15 | 29 | 2 | 4 | 31 | 180 |
| paddleocr | 124 | 10 | 9 | 4 | 9 | 24 | 180 |

Files: `hypotheses.csv`, `value_f1_by_volume.csv`, `invalid_evidence.csv`, and the frozen code's own tables (`ocr_to_extraction_p2.csv`, `name_loss_by_text.csv`, `name_loss_cases.csv`, `value_f1_bootstrap_p2.csv`).
