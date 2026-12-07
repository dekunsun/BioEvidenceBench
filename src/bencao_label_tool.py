"""Bencao gangmu test set: build the one-page tool for the scan check and the labelling.

    python src/bencao_label_tool.py [out_dir]   -> <out_dir>/index.html and <out_dir>/scans/<half-leaf>.jpg
                                                  (default results/bencao_test/label_tool/)

The frozen test plan (docs/notes/bencao_prereg.md, section 3) asks for a click tool over the
scan-verified text that shows the scan and that text only: nothing pre-filled, no OCR, no model output.
At the author's request for the simplest procedure (2026-12-07) the scan check is done in the same page:
for each half-leaf she first corrects the Kanripo lines against the scan, confirms them, and only then
labels that text (select characters, press a key for the field). The page saves to its own store; her
saved documents are the delivery and are archived unchanged before anything is run.

What the page stores per half-leaf (document pages/<half-leaf>):
  lines      the text after her scan check, one manuscript column per line
  notes      her optional note per line
  checked    she confirmed the text
  labels     [{l: line (1-based), s: start in that line (code points), t: text ("\n" at a column break),
               f: field, p: needs an expert}]
  done       she finished the half-leaf
  sec_check, sec_label   active seconds in each step (no input for 90 s stops the clock)

Template: src/bencao_label_tool.html. Kanripo text is CC BY-SA 4.0, so the built page carries that licence;
the scans are public domain (Internet Archive 06048793.cn).
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bencao"
RARE = {"𢎞": "弘", "𠻳": "嗽", "䍐": "罕", "䖅": "蘦", "䘖": "銜", "㗋": "喉"}   # as in bencao_pilot.RARE (frozen file)


def main(out: Path) -> None:
    pages = []
    (out / "scans").mkdir(parents=True, exist_ok=True)
    for r in pd.read_csv(DATA / "test_pages.csv").itertuples():
        lines = (DATA / "kanripo_plain" / f"{r.half_leaf}.txt").read_text(encoding="utf-8").split("\n")
        shutil.copyfile(ROOT / "results" / "bencao_test" / "pages" / f"{r.half_leaf}.jpg", out / "scans" / f"{r.half_leaf}.jpg")
        pages.append({"id": r.half_leaf, "volume": r.volume, "ia_n": int(r.ia_image_n), "img": f"scans/{r.half_leaf}.jpg",
                      "lines": lines})
    safe = lambda obj: json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")
    html = (ROOT / "src" / "bencao_label_tool.html").read_text(encoding="utf-8")
    html = html.replace("__PAGES__", safe(pages)).replace("__RARE__", safe(RARE))
    (out / "index.html").write_text(html, encoding="utf-8")
    print(out / "index.html", sum(len(p["lines"]) for p in pages), "lines on", len(pages), "half-leaves")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "bencao_test" / "label_tool")
