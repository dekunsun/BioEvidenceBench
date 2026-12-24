"""Visual review sheets for two reference strings that no OCR version reproduces.

    python studies/proxy-validity-audit/scripts/gold_string_check.py
    -> studies/proxy-validity-audit/results/gold_string_check/butler_8992408_emberizin.png
    -> studies/proxy-validity-audit/results/gold_string_check/reeve_8967281_turritell.png
    -> studies/proxy-validity-audit/results/gold_string_check/ocr_readings.csv

Review material for the author, who decides; no gold file and no transcription is changed, and nothing
here enters a result. Needs the network once: page scans come from the IMPACT ground-truth set
(finebooks/bhl-impact-gt, CC BY 3.0) and are checked against the SHA-256 in data/level3/pages.csv; they
are cached outside the repository and not committed. Not part of reproduce.sh (which runs offline).
Word positions: the author's gold boxes (gold/gold_boxes_gloria_test.csv) for the two strings; the
comparison words were located by eye on the scan and are fixed below. Every text string shown is
copied from a project file at run time.
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "studies" / "proxy-validity-audit" / "results" / "gold_string_check"
CACHE = Path(os.environ.get("SCAN_CACHE", "/tmp/scan_cache"))
HF = "https://huggingface.co/datasets/finebooks/bhl-impact-gt/resolve/main/"
NOTE = "Scan: Biodiversity Heritage Library via IMPACT ground truth (finebooks/bhl-impact-gt), CC BY 3.0. Review material; the author decides."

# (page, box, pattern that finds the word in the expert transcription of that page, what is certain about the word)
CASES = {
    "butler_8992408_emberizin": dict(
        book="Butler 1907", page=8992408, gold="Emberizin", context=(180, 1690, 2110, 1885),
        compare=[(8992612, (660, 365, 880, 430), r"Alaudid\w", "same italic face; a family name, ending -idæ by rule"),
                 (8992612, (930, 2300, 1130, 2380), r"c\wlivox", "same italic face; GBIF spells this name coelivox"),
                 (8992489, (369, 350, 765, 387), r"FRINGILLID\w", "small capitals, same book; ending -IDÆ")]),
    "reeve_8967281_turritell": dict(
        book="Reeve 1849", page=8967281, gold="Turritell", context=(1230, 1035, 2160, 1180),
        compare=[(8967281, (880, 436, 1045, 486), r"s\wpissim\w", "same italic face, same page; Latin adverb"),
                 (8967281, (560, 632, 665, 684), r"s\wp\w(?= medio)", "same italic face, same page; Latin adverb"),
                 (8967281, (905, 1452, 990, 1502), r"stri\w(?= of)", "roman face, same page"),
                 (8967281, (900, 2402, 1020, 2452), r"Natur\w", "roman face, same page")]),
}


def scan(page: int) -> Image.Image:
    row = next(r for r in csv.DictReader(open(ROOT / "data" / "level3" / "pages.csv")) if int(r["PageID"]) == page)
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{page}.webp"
    if not f.exists():
        f.write_bytes(requests.get(HF + row["file_name"], timeout=120, headers={"User-Agent": "fetch-script"}).content)
    raw = f.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row["webp_sha256"], f"image differs for {page}"
    return Image.open(io.BytesIO(raw)).convert("RGB")


def word(page: int, pattern: str) -> str:
    return re.search(pattern, (ROOT / "data" / "sample" / "expert" / f"{page}.txt").read_text(encoding="utf-8")).group(0)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    boxes = pd.read_csv(ROOT / "gold" / "gold_boxes_gloria_test.csv")
    ment = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv")
    readings = []
    for name, c in CASES.items():
        g = boxes[(boxes.page_id == c["page"]) & boxes.text.str.startswith(c["gold"]) & (boxes.text.str.len() == len(c["gold"]) + 1)
                  & ~boxes.text.str.endswith("a")].iloc[0]
        gold, box = g.text, (int(g.x0), int(g.y0), int(g.x1), int(g.y1))
        m = ment[(ment.page_id == c["page"]) & (ment.gold_text == gold)]
        r = m.assign(reading=m.ocr_text.fillna("(not located)")).groupby("reading").ocr.agg(["size", lambda s: "; ".join(sorted(s))]).reset_index()
        r.columns = ["reading", "versions", "which"]
        r = r.sort_values("versions", ascending=False)
        readings.append(r.assign(page_id=c["page"], reference_string=gold)[["page_id", "reference_string", "reading", "versions", "which"]])
        line = next(ln for ln in (ROOT / "data" / "sample" / "expert" / f"{c['page']}.txt").read_text(encoding="utf-8").splitlines() if gold in ln)
        im = scan(c["page"])
        n = len(c["compare"])
        fig = plt.figure(figsize=(15, 11.5), facecolor="white")
        gs = fig.add_gridspec(4 + (n + 1) // 2, 3, width_ratios=[1.15, 1, 1], height_ratios=[0.9, 1.5, 0.05, 1.1] + [1.1] * ((n + 1) // 2 - 1) + [1.6],
                              hspace=0.45, wspace=0.12, left=0.02, right=0.98, top=0.93, bottom=0.04)
        fig.suptitle(f"{c['book']}, BHL page {c['page']}: is the reference string  {gold}  what is printed?", fontsize=15, fontweight="bold", x=0.02, ha="left")
        ax = fig.add_subplot(gs[:, 0]); ax.imshow(im); ax.axis("off"); ax.set_title("1. Whole page (red: the word)", fontsize=11, loc="left")
        ax.add_patch(Rectangle((box[0] - 25, box[1] - 20), box[2] - box[0] + 50, box[3] - box[1] + 40, fill=False, ec="#c0392b", lw=2))
        ax = fig.add_subplot(gs[0, 1:]); ax.imshow(im.crop(c["context"])); ax.axis("off"); ax.set_title("2. Context on the scan", fontsize=11, loc="left")
        pad = (box[0] - 45, box[1] - 22, box[2] + 45, box[3] + 22)
        ax = fig.add_subplot(gs[1, 1:]); ax.imshow(im.crop(pad).resize(((pad[2] - pad[0]) * 5, (pad[3] - pad[1]) * 5), Image.LANCZOS)); ax.axis("off")
        ax.set_title(f"3. The word, enlarged five times.   Reference (expert transcription and gold): {gold}", fontsize=11, loc="left")
        for i, (pg, b, pat, why) in enumerate(c["compare"]):
            ax = fig.add_subplot(gs[3 + i // 2, 1 + i % 2]); cim = scan(pg).crop(b)
            ax.imshow(cim.resize((cim.width * 5, cim.height * 5), Image.LANCZOS)); ax.axis("off")
            ax.set_title(f"4{'abcd'[i]}. p. {pg}; transcribed as  {word(pg, pat)}\n{why}", fontsize=9.5, loc="left")
        ax = fig.add_subplot(gs[-1, 1:]); ax.axis("off")
        txt = f"Transcription line (data/sample/expert/{c['page']}.txt):\n  {line}\n\nReadings of the 27 text versions in results/ocr_ladder/mentions.csv (none equals the reference):\n"
        items = [f"{x.versions:>2} x {x.reading.strip():<14}" for x in r.itertuples()]
        txt += "\n".join("  " + "   ".join(items[i:i + 3]) for i in range(0, len(items), 3))
        txt += "\n(a trailing * is Markdown emphasis left in the OCR output)"
        ax.text(0, 1, txt, va="top", ha="left", fontsize=10, family="DejaVu Sans Mono")
        fig.text(0.02, 0.012, NOTE, fontsize=8.5, color="#555")
        fig.savefig(OUT / f"{name}.png", dpi=130); plt.close(fig)
        print(name, gold, box)
    pd.concat(readings).to_csv(OUT / "ocr_readings.csv", index=False)


if __name__ == "__main__":
    main()
