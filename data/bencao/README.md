# `data/bencao/`: the *Bencao gangmu* case (classical Chinese)

The *Bencao gangmu* (本草綱目, the Compendium of Materia Medica, completed 1578) is the project's external
case in classical Chinese. It is separate from the core study of two English books and is reported
separately: an exploratory pilot on six half-leaves, and a frozen test set of eight half-leaves that has
not been run yet. The pages come from the Siku quanshu manuscript copy, volume 12 (卷十二上 and 卷十二下).

Start with the pilot report, [`results/bencao_pilot/REPORT.md`](../../results/bencao_pilot/REPORT.md).
Licences for the files here are in [`LICENSE.md`](LICENSE.md): the Kanripo transcription is CC BY-SA 4.0,
and any file that carries its text has the same licence.

| Path | What it holds |
| --- | --- |
| `pilot_pages.csv` | the six development half-leaves, with the scan each one comes from |
| `kanripo/`, `kanripo_plain/` | the Kanripo transcription (`KR3e0079`) of the sampled half-leaves, with and without mark-up |
| `verified_plain/` | the reference text of the six development half-leaves after the author checked every line against the scan |
| `scan_status.csv`, `scan_verify_changes.csv`, `scan_verify_working.csv` | the scan check: status per half-leaf and each line the author corrected |
| `legacy_ia/`, `tesseract_chi_tra_vert/`, `paddleocr/`, `claude_haiku/`, `claude_opus/` | OCR readings of the same half-leaves, one folder per reader |
| `common_ws/` | the same passages in the common printed edition (Chinese Wikisource text), used by the edition probe: does a model read the manuscript or recall the common text? |
| `probe_a_changes.csv` | the author's decisions on single sites of that probe |
| `variant_table.csv` | glyph variants folded for the auxiliary OCR metric only (frozen) |
| `locality_link_keys.csv` | look-up keys derived from place-name mentions by a fixed rule |
| `labelling_time.csv` | the author's approximate labelling time per half-leaf (self-reported) |
| `test_candidates.csv`, `test_pages.csv` | the test set: candidate half-leaves and the eight chosen by a fixed rule and seed |
| `received/` | the author's deliveries, archived unchanged |
| `FREEZE_bencao.json` | hashes of the frozen guide, prompt, scorer, variant table, OCR settings and development gold; check with `python src/bencao_freeze.py --verify` |
| `prereg_freeze.json` | hash of the frozen test plan, [`docs/notes/bencao_prereg.md`](../../docs/notes/bencao_prereg.md) |

File names use half-leaf identifiers such as `036-1b`: Kanripo file 036, leaf 1, side b.
