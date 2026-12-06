# Licences for `data/bencao/` and `results/bencao_pilot/`

These files are **not** covered by the project's MIT (code) or CC BY 4.0 (gold) licences.

| Files | Source | Licence |
| --- | --- | --- |
| `kanripo/*.txt`, `kanripo_plain/*.txt`, the `kanripo_text` column of `results/bencao_pilot/scan_verify.xlsx` | Kanseki Repository (漢籍リポジトリ), `kanripo/KR3e0079`, file `KR3e0079_036.txt`, base edition WYG (文淵閣四庫全書); `kanripo_plain` only removes its markup | **CC BY-SA 4.0** (collection-level statement of the Kanseki Repository). Attribution: Kanseki Repository, https://github.com/kanripo/KR3e0079. Adaptations here are shared under the same licence |
| `results/bencao_pilot/pages/*.jpg` | CADAL scan 06048793 (Zhejiang University Library) of the 文淵閣四庫全書 manuscript, held on Wikimedia Commons as "File:CADAL06048793 本草綱目·卷十二上~卷十二下.djvu"; working copies downloaded from Internet Archive item 06048793.cn | Public domain: `{{PD-scan|PD-old-100-expired}}` on Commons |
| `legacy_ia/*.txt` | Internet Archive's Tesseract 5.3 OCR of the same scan | Machine output of a public-domain scan; no rights claimed |
| `tesseract_chi_tra_vert/*.txt`, `paddleocr/*.txt`, `claude_haiku/*.txt`, `claude_opus/*.txt` | OCR readings of the same scan made for this project (Tesseract, PaddleOCR, Claude models) | Machine output of a public-domain scan; no rights claimed |
| `verified_plain/*.txt` | The Kanripo transcription above with the author's line-by-line corrections against the scan | CC BY-SA 4.0, same attribution as the Kanripo files |
| `common_ws/*.txt` | Passages of 本草綱目/草之一 from Chinese Wikisource (zh.wikisource.org), fetched 2026-11-23 by `src/bencao_probes.py` | The work itself is in the public domain; Wikisource text is offered under CC BY-SA 4.0 (the site's terms of use; not checked for this page separately). Attribution: Chinese Wikisource contributors |

Any later file that carries Kanripo text, including gold annotations with a `text` column, is released
under CC BY-SA 4.0 with the same attribution. Ask the maintainers before redistributing more than the
sampled pages.
