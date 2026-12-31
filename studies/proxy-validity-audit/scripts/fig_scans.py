"""Figure: two words on the scanned pages of Butler 1907.

    python studies/proxy-validity-audit/scripts/fig_scans.py
    -> studies/proxy-validity-audit/figures/fig6_scans.{pdf,png}

A: BHL page 8992379, the printed name that the legacy OCR misreads and both models quote.
B: BHL page 8992489, a name the expert transcription misspells; the author recorded the scan's reading
   in the gold column `scan_text` on 2026-11-19, and the scorer accepts either.
Needs the network once: scans come from the IMPACT ground-truth set (finebooks/bhl-impact-gt, CC BY 3.0),
are checked against the SHA-256 in data/level3/pages.csv and cached outside the repository. Not part of
reproduce.sh; the figure file is committed. Word boxes are the author's gold boxes; every string shown is
read from a project file.
"""
import csv
import hashlib
import io
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
from PIL import Image  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
CACHE = Path(os.environ.get("SCAN_CACHE", "/tmp/scan_cache"))
HF = "https://huggingface.co/datasets/finebooks/bhl-impact-gt/resolve/main/"
BLUE, RED, INK, MUTED = "#1f5fa8", "#b23b3b", "#111111", "#555555"


def scan(page: int) -> Image.Image:
    row = next(r for r in csv.DictReader(open(ROOT / "data" / "level3" / "pages.csv")) if int(r["PageID"]) == page)
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{page}.webp"
    if not f.exists():
        f.write_bytes(requests.get(HF + row["file_name"], timeout=120, headers={"User-Agent": "fetch-script"}).content)
    raw = f.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row["webp_sha256"], f"image differs for {page}"
    return Image.open(io.BytesIO(raw)).convert("RGB")


def main() -> None:
    boxes = pd.read_csv(ROOT / "gold" / "gold_boxes_gloria_test.csv")
    gold = pd.read_csv(ROOT / "gold" / "gold_mentions_gloria_test.csv")
    flags = pd.read_csv(ROOT / "results" / "analysis_test_main" / "rq4_flags.csv")
    # A: the mention whose legacy-OCR value is wrong, flagged, and agreed by both models
    a = flags[(flags.page_id == 8992379) & (flags.version == "legacy") & (flags.condition == "G1") & (flags.gold_text == "M. minuta")].iloc[0]
    assert bool(a.flagged) and bool(a.agree) and a.outcome != "tp_value"
    abox = boxes[(boxes.page_id == 8992379) & (boxes.start == int(a.m_start))].iloc[0]
    # B: the row whose scan_text differs from the transcription
    b = gold[(gold.page_id == 8992489) & gold.scan_text.fillna("").str.strip().ne("")].iloc[0]
    bbox = boxes[(boxes.page_id == 8992489) & (boxes.start == b.start)].iloc[0]
    panels = [("A   Shared OCR error", "Butler (1907) · BHL page 8992379", abox, 8992379,
               [("Printed", a.gold_text, BLUE), ("Legacy OCR, both models", a.value, RED)]),
              ("B   Transcription error", "Butler (1907) · BHL page 8992489", bbox, 8992489,
               [("Printed (gold scan_text)", b.scan_text, BLUE), ("Expert transcription", b.text, RED)])]
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.5))
    for ax, (title, sub, bx, page, rows) in zip(axes, panels):
        ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.text(0, 0.99, title, fontsize=8.5, fontweight="bold", color=INK, va="top")
        ax.text(0, 0.84, sub, fontsize=6.3, color=MUTED, va="top")
        crop = scan(page).crop((int(bx.x0) - 60, int(bx.y0) - 14, int(bx.x1) + 60, int(bx.y1) + 14))
        h = 0.34; w = h * crop.width / crop.height * (1.5 / 3.4)
        ax.imshow(crop, extent=(0.02, min(0.02 + w, 0.98), 0.36, 0.36 + h), aspect="auto", zorder=2)
        for i, (lab, val, col) in enumerate(rows):
            y = 0.24 - i * 0.16
            ax.text(0, y, lab, fontsize=6.3, color=MUTED, va="top")
            ax.text(0.40, y, val, fontsize=7.5, fontweight="bold", color=col, va="top")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02, wspace=0.06)
    for ext in ("pdf", "png"):
        fig.savefig(HERE / "figures" / f"fig6_scans.{ext}", dpi=300)
    print(a.gold_text, a.value, b.scan_text, b.text)


if __name__ == "__main__":
    main()
