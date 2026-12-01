"""Build poster/poster_v6.html: the printed A1 poster (v5, poster/poster.html, left untouched) plus the
image-level grounding result of 2026-12-01 (the author: keep the original, add a version).

    python src/build_poster_v5.py        # only if v5 itself must be rebuilt
    python src/build_poster_v6.py && node poster/render.js "$PWD/poster" poster_v6 A1

v6 = v5 with one change in box 06: a fourth rule, "Borrow image positions from OCR word boxes, not from the
model" (right box 96% against 40%, exploratory; results/level3_anchor/TEST_REPORT_ALL.md). The numbers are
read from the results file at build time. Everything else is the v5 page, character for character.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    c = pd.read_csv(ROOT / "results" / "level3_anchor" / "test_controlled_boxes_all.csv")
    c = c[(c.subset == "all") & (c.book == "both")].set_index("route").strict_hit_among_boxed
    hocr, vision = round(100 * c["R4c_opusG1_dots_hocr_anchor"]), round(100 * c["R1_opus_V3_image"])
    s = (ROOT / "poster" / "poster.html").read_text(encoding="utf-8")
    old_title = "Three rules for evidence-grounded scientific agents"
    old_last = "<li><b>Verify against the source, not consensus.</b> 99–100% model agreement still passed 50 and 75 errors.</li>"
    assert s.count(old_title) == 1 and s.count(old_last) == 1
    s = s.replace(old_title, "Four rules for evidence-grounded scientific agents")
    s = s.replace(old_last, old_last + "\n      <li><b>Borrow image positions from OCR word boxes, not from the model.</b> "
                  f"Right box {hocr}% against {vision}% when the model draws it.*</li>")
    (ROOT / "poster" / "poster_v6.html").write_text(s, encoding="utf-8")
    print(f"written poster/poster_v6.html (hOCR {hocr}%, vision {vision}%)")


if __name__ == "__main__":
    main()
