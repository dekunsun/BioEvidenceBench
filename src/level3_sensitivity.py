"""Level 3 sensitivity checks on the gold boxes (exploratory; decided after the main scores were seen).

    python src/level3_sensitivity.py      -> results/level3_anchor/SENSITIVITY.md, sensitivity_*.csv

(a) Ink-tightened gold: each of the author's boxes is shrunk to the ink inside it. Rule: grey level of the
    scan inside the box, Otsu threshold computed inside that box, ink = pixels darker than it; the box
    becomes the bounding box of the ink pixels, ignoring rows and columns with fewer than 2 ink pixels
    (specks). A box with no ink left keeps its drawn size. No OCR or model output is used.
(b) Without values broken across lines: gold mentions drawn as more than one box are left out, together
    with the predictions paired to them.
Every route is re-scored with the frozen functions of src/level3_score.py (pairing, union IoU >= 0.5,
bootstrap seed 20261201); only the gold boxes or the set of mentions change.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA  # noqa: E402
import level3_score as L  # noqa: E402
import level3_gpu_routes as G  # noqa: E402

OPUS_OCRIA = "20261201-ocria_claude-opus-5-5_test_G1"


def otsu(v: np.ndarray) -> float:
    hist = np.bincount(v.ravel(), minlength=256).astype(float)
    p = hist / hist.sum()
    w = np.cumsum(p)
    mu = np.cumsum(p * np.arange(256))
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mu[-1] * w - mu) ** 2 / (w * (1 - w))
    return float(np.nanargmax(between))


def tighten(gray: np.ndarray, b: list) -> list:
    x0, y0, x1, y1 = (int(round(v)) for v in b)
    crop = gray[max(0, y0):y1, max(0, x0):x1]
    if crop.size == 0:
        return b
    ink = crop < otsu(crop)
    rows, cols = np.where(ink.sum(1) >= 2)[0], np.where(ink.sum(0) >= 2)[0]
    if not len(rows) or not len(cols):
        return b
    return [x0 + cols[0], y0 + rows[0], x0 + cols[-1] + 1, y0 + rows[-1] + 1]


def tightened_boxes(gb: dict) -> tuple[dict, pd.DataFrame]:
    out, stats, grays = {}, [], {}
    for k, boxes in gb.items():
        if k[0] not in grays:
            grays[k[0]] = np.asarray(Image.open(DATA / "cache" / "images" / f"{k[0]}.webp").convert("L"))
        nb = [tighten(grays[k[0]], b) for b in boxes]
        out[k] = nb
        for a, c in zip(boxes, nb):
            stats.append({"area_ratio": ((c[2] - c[0]) * (c[3] - c[1])) / max(1, (a[2] - a[0]) * (a[3] - a[1]))})
    return out, pd.DataFrame(stats)


def routes() -> dict:
    return {"R1_opus_V3_image": L.v3_predictions(),
            "R2_ocria_text_ocria_attention": G.predictions(OPUS_OCRIA, G.VERSION, "attention"),
            "R2c_opusG1_dots_ocria_attention": G.predictions(L.OPUS_RUN, "modern_dots-mocr", "attention"),
            "R3_ocria_text_nano_anchor": G.predictions(OPUS_OCRIA, G.VERSION, "nano"),
            "R3c_opusG1_dots_nano_anchor": L.controlled_predictions("nano"),
            "R4c_opusG1_dots_hocr_anchor": L.controlled_predictions("hocr")}


def main() -> None:
    if not L.verify():
        sys.exit("Frozen files changed; not scoring.")
    g, gb = L.gold_mentions(), L.gold_boxes()
    subs = L.subsets(g)
    tb, tstats = tightened_boxes(gb)
    multi = subs["multi_box"]
    g_nomulti = g[~g.apply(lambda r: (r.page_id, r.start, r.end, r.field) in multi, axis=1)]
    preds = routes()
    gf, cf = [], []
    for setting, gold, boxes in [("as drawn", g, gb), ("(a) ink-tightened", g, tb), ("(b) no multi-line values", g_nomulti, gb)]:
        rng = np.random.default_rng(20261201)
        for name, pred in preds.items():
            pr = L.pair(pred, g, boxes)
            if setting.startswith("(b)"):
                pr = pr[~pr.gold_key.isin(multi)]
            gf.append(L.grounded_f1(pr, gold, rng).assign(route=name, setting=setting))
            c = L.controlled(pr, {})
            cf.append(c[c.subset == "all"].assign(route=name, setting=setting))
    gf, cf = pd.concat(gf), pd.concat(cf)
    gf.to_csv(L.OUT / "sensitivity_grounded_f1.csv", index=False)
    cf.to_csv(L.OUT / "sensitivity_controlled_boxes.csv", index=False)
    wide = gf.pivot_table(index="route", columns=["setting", "book"], values="grounded_value_F1")
    hit = cf[cf.book == "both"].pivot_table(index="route", columns="setting", values="strict_hit_among_boxed")
    lines = ["# Level 3 sensitivity checks (exploratory; rules written after the main scores were seen)", "",
             f"(a) ink-tightened gold boxes: median area {tstats.area_ratio.median():.2f} of the drawn box "
             f"(10th–90th percentile {tstats.area_ratio.quantile(.1):.2f}–{tstats.area_ratio.quantile(.9):.2f}); "
             f"(b) {len(multi)} mentions drawn as more than one box left out.", "",
             "## Grounded value F1", "", wide.round(3).to_markdown(), "",
             "## Strict hit among boxed (value-correct predictions, both books)", "", hit.round(3).to_markdown(), ""]
    (L.OUT / "SENSITIVITY.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
