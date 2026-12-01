"""Level 3 (image) grounding: score the routes against the author's gold boxes (exploratory).

Plan: docs/notes/level3_plan.md (frozen in data/level3/FREEZE_level3.json before any test route ran).
Gold: gold/gold_boxes_gloria_test.csv (350 primary test mentions, one or more boxes each, drawn by
the author on blank scans; pixel coordinates of data/cache/images/<page>.webp).

    python src/level3_score.py freeze            # hash plan, scorer, matcher, gold boxes (before running)
    python src/level3_score.py verify            # nothing frozen has changed
    LIT=... python src/level3_score.py run       # run the $0 routes and score them

Routes scored here (no paid calls):
  R1  Opus V3 run (reads the image, draws one 0-1000 box per value)       results/20261120-0153_explore_V3
  R3c frozen Opus G1 extraction on modern_dots-mocr, boxes from OCRia-nano-1 line boxes + local quote
      anchors (src/anchor_boxes.py, threshold 65)
  R4c the same extraction, boxes from BHL legacy hOCR word boxes + local quote anchors
R2 (OCRia-1 + ocria_grounding) and R3 with OCRia-1 text need a GPU and are scored by the same functions
once run.

Overlap of a predicted box set P with a gold box set G is the union IoU on the pixel grid:
area(UP & UG) / area(UP | UG). A box is right when union IoU >= 0.5; wrong when < 0.1.

Metrics, per book, page bootstrap (seed 20261201):
  grounded value F1   denominator all strict gold primary mentions; a true positive needs field, value
                      (score.py value level, one-to-one) and union IoU >= 0.5
  controlled boxes    among value-correct predictions of one fixed extraction: coverage (given a box),
                      strict hit among boxed, wrong-box rate (boxed, IoU < 0.1), honest degradation
                      (text_verified_box_missing / box_ambiguous)
Subsets: names hOCR could not match in the earlier V3 check (`no_target`), names damaged in legacy OCR
(results/ocr_ladder/mentions.csv, legacy, not preserved), values drawn as more than one box (line breaks).
R1 values carry no text position: each is paired with a value-equal gold mention of the same field by
the assignment that maximises IoU (lenient in R1's favour; stated in the report).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, ROOT  # noqa: E402
from score import (assign_pairs, char_map, load_gold, map_span, norm_value,  # noqa: E402
                   page_text)

PRIMARY = ["taxon", "person", "locality", "institution", "date"]
OUT = ROOT / "results" / "level3_anchor"
FREEZE = DATA / "level3" / "FREEZE_level3.json"
FROZEN = ["docs/notes/level3_plan.md", "src/level3_score.py", "src/anchor_boxes.py",
          "gold/gold_boxes_gloria_test.csv", "gold/received/2026-11-30_gold_boxes_test_gloria.csv",
          "results/level3_anchor/dev_threshold_sweep_modern_dots-mocr.csv",
          "results/level3_anchor/dev_threshold_sweep_legacy.csv"]
OPUS_RUN = "20261119-2052_claude-opus-5-5_test_batch"
V3_RUN = "20261120-0153_explore_V3"
THRESHOLD = 65.0
HIT, WRONG = 0.5, 0.1


# ---------------------------------------------------------------- geometry
def union_iou(pred: list, gold: list) -> float:
    """IoU of the union of boxes `pred` with the union of boxes `gold` (each [x0, y0, x1, y1])."""
    if not pred or not gold:
        return 0.0
    allb = np.array(pred + gold, dtype=float)
    x0, y0 = np.floor(allb[:, :2].min(0)).astype(int)
    x1, y1 = np.ceil(allb[:, 2:].max(0)).astype(int)
    shape = (max(1, y1 - y0), max(1, x1 - x0))

    def mask(bs):
        m = np.zeros(shape, dtype=bool)
        for b in bs:
            a, c = int(round(b[0])) - x0, int(round(b[2])) - x0
            r, s = int(round(b[1])) - y0, int(round(b[3])) - y0
            m[max(0, r):max(0, s), max(0, a):max(0, c)] = True
        return m
    p, g = mask(pred), mask(gold)
    union = (p | g).sum()
    return float((p & g).sum() / union) if union else 0.0


# ---------------------------------------------------------------- gold
def gold_boxes() -> dict:
    d = pd.read_csv(ROOT / "gold" / "gold_boxes_gloria_test.csv", keep_default_na=False)
    out = {}
    for r in d.itertuples():
        k = (int(r.page_id), int(r.start), int(r.end), r.field)
        out.setdefault(k, [])
        if str(r.x0).strip() != "":
            out[k].append([float(r.x0), float(r.y0), float(r.x1), float(r.y1)])
    return out


def gold_mentions() -> pd.DataFrame:
    g = load_gold(ROOT / "gold" / "gold_mentions_gloria_test.csv")
    g = g[g.field.isin(PRIMARY)].copy()
    g["page_id"] = g.page_id.astype(int)
    return g


def subsets(g: pd.DataFrame) -> dict:
    """Keys of the reported subsets."""
    gb = gold_boxes()
    out = {"multi_box": {k for k, v in gb.items() if len(v) > 1}}
    try:
        ba = pd.read_csv(ROOT / "results" / "vision_boxes" / "box_accuracy.csv")
        nt = ba[ba.outcome == "no_target"]
        vals = {(int(r.page_id), norm_value(r.value), r.field) for r in nt.itertuples()}
        text = {(int(r.page_id), int(r.start), int(r.end), r.field): r.text for r in g.itertuples()}
        out["hocr_no_target"] = {k for k in gb if k in text and (k[0], norm_value(text[k]), k[3]) in vals}
    except FileNotFoundError:
        out["hocr_no_target"] = set()
    m = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv")
    m = m[(m.ocr == "legacy (BHL)") & (m.split == "test") & (~m.preserved.astype(bool))]
    out["damaged_legacy"] = {(int(r.page_id), int(r.start), int(r.end), r.field) for r in m.itertuples()} & set(gb)
    return out


# ---------------------------------------------------------------- box sources
def _image_size(pid: int) -> tuple[int, int]:
    from PIL import Image
    with Image.open(DATA / "cache" / "images" / f"{pid}.webp") as im:
        return im.size


def hocr_items(pid: int):
    """hOCR lines of the test page as anchor_boxes Items, each with its word boxes."""
    import html as html_
    from anchor_boxes import Item
    from box_accuracy import best_page
    gt = pd.read_parquet(DATA / "cache" / "gt_english.parquet", columns=["PageID", "BarCode"])
    barcode = dict(zip(gt.PageID.astype(int), gt.BarCode))[pid]
    h = (DATA / "cache" / "hocr" / f"{barcode}.html").read_text(encoding="utf-8")
    page_re = re.compile(r'<div class="ocr_page" id="page_(\d+)" title="bbox 0 0 (\d+) (\d+);')
    starts = [(m.start(), int(m.group(2)), int(m.group(3))) for m in page_re.finditer(h)]
    word_re = re.compile(r'class="ocrx_word"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+);[^"]*"[^>]*>([^<]*)<')
    line_split = re.compile(r'class="ocr_line"')
    pages = []
    for i, (s, w, hh) in enumerate(starts):
        seg = h[s: starts[i + 1][0] if i + 1 < len(starts) else len(h)]
        lines = []
        for part in line_split.split(seg)[1:]:
            ws = [(int(a), int(b), int(c), int(d), html_.unescape(t).strip()) for a, b, c, d, t in word_re.findall(part)]
            ws = [x for x in ws if x[4]]
            if ws:
                lines.append(ws)
        pages.append({"w": w, "h": hh, "lines": lines,
                      "words": [x for ln in lines for x in ln]})
    pg = best_page(pages, page_text("legacy", pid))
    W, H = _image_size(pid)
    assert (pg["w"], pg["h"]) == (W, H), f"hOCR page size differs from the image for {pid}"
    items = []
    for ln in pg["lines"]:
        text, words, pos = "", [], 0
        for x0, y0, x1, y1, t in ln:
            if text:
                text += " "
            words.append((len(text), len(text) + len(t), (x0, y0, x1, y1)))
            text += t
        items.append(Item(text, min(w[0] for w in ln), min(w[1] for w in ln),
                          max(w[2] for w in ln) - min(w[0] for w in ln),
                          max(w[3] for w in ln) - min(w[1] for w in ln), words=words))
    return items


def nano_items(pid: int):
    from anchor_boxes import items_from_nano, nano_page
    page = nano_page(pid)
    W, H = _image_size(pid)
    sx, sy = W / page["width"], H / page["height"]
    items = items_from_nano(page)
    for it in items:
        it.x, it.y, it.w, it.h = it.x * sx, it.y * sy, it.w * sx, it.h * sy
    return items


# ---------------------------------------------------------------- predictions
def controlled_predictions(source: str) -> pd.DataFrame:
    """Frozen Opus G1 extraction on modern_dots-mocr; boxes from `source` (nano | hocr)."""
    from anchor_boxes import locate
    m = pd.read_csv(ROOT / "results" / OPUS_RUN / "test_mentions.csv", dtype=str, keep_default_na=False)
    m = m[(m.version == "modern_dots-mocr") & (m.condition == "G1") & m.field.isin(PRIMARY)].copy()
    m["page_id"] = m.page_id.astype(int)
    rows = []
    for pid in sorted(m.page_id.unique()):
        text = page_text("modern_dots-mocr", pid)
        items = nano_items(pid) if source == "nano" else hocr_items(pid)
        for r in m[m.page_id == pid].itertuples():
            box, status = None, "no_position"
            if r.start != "":
                res = locate(text, int(r.start), int(r.end), items, threshold=THRESHOLD)
                status = res["status"]
                box = [list(b) for b in res["boxes"]] if res["status"] == "boxed" else None
            rows.append({"page_id": pid, "field": r.field, "value": r.value, "start": r.start, "end": r.end,
                         "version": "modern_dots-mocr", "box_status": status, "boxes": box})
    return pd.DataFrame(rows)


def v3_predictions() -> pd.DataFrame:
    m = pd.read_csv(ROOT / "results" / V3_RUN / "test_mentions.csv", dtype=str, keep_default_na=False)
    m = m[m.field.isin(PRIMARY)].copy()
    m["page_id"] = m.page_id.astype(int)
    rows = []
    for r in m.itertuples():
        W, H = _image_size(r.page_id)
        box = None
        if r.box.strip():
            b = json.loads(r.box)
            box = [[b[0] * W / 1000, b[1] * H / 1000, b[2] * W / 1000, b[3] * H / 1000]]
        rows.append({"page_id": r.page_id, "field": r.field, "value": r.value, "start": "", "end": "",
                     "version": "image", "box_status": "boxed" if box else "no_box", "boxes": box})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- pairing and scoring
def pair(pred: pd.DataFrame, g: pd.DataFrame, gb: dict) -> pd.DataFrame:
    """One row per prediction with the gold mention it matches at value level (or none) and its IoU."""
    out = []
    for pid in sorted(set(g.page_id)):
        gp = g[g.page_id == pid]
        pp = pred[pred.page_id == pid]
        for field in PRIMARY:
            gl = gp[gp.field == field].to_dict("records")
            pl = pp[pp.field == field].to_dict("records")
            if not pl:
                continue
            if pl[0]["version"] == "image":  # no positions: value-equal pairing, max IoU
                w = np.zeros((len(pl), len(gl)))
                for i, p in enumerate(pl):
                    for j, gr in enumerate(gl):
                        acc = {norm_value(gr["text"])} | ({norm_value(gr["scan_text"])} if str(gr.get("scan_text", "")).strip() else set())
                        if norm_value(p["value"]) in acc:
                            k = (pid, int(gr["start"]), int(gr["end"]), field)
                            w[i, j] = 1e6 + union_iou(p["boxes"] or [], gb.get(k, []))
                pairs = []
                if w.size:
                    r_, c_ = linear_sum_assignment(w, maximize=True)
                    pairs = [(i, j) for i, j in zip(r_, c_) if w[i, j] > 0]
            else:
                cmap = char_map(page_text(pl[0]["version"], pid), page_text("expert", pid))
                for p in pl:
                    sp = map_span(cmap, int(p["start"]), int(p["end"])) if p["start"] != "" else None
                    p["m_start"], p["m_end"] = (sp if sp else (None, None))
                pairs = assign_pairs(gl, pl, "value")
            by_p = dict(pairs)
            for i, p in enumerate(pl):
                j = by_p.get(i)
                k = (pid, int(gl[j]["start"]), int(gl[j]["end"]), field) if j is not None else None
                amb = j is not None and gl[j].get("adjudication", "") == "ambiguous"
                iou = union_iou(p["boxes"] or [], gb.get(k, [])) if k else None
                out.append({"page_id": pid, "field": field, "value": p["value"], "box_status": p["box_status"],
                            "gold_key": k, "on_ambiguous": amb, "iou": iou,
                            "n_boxes": len(p["boxes"] or [])})
    return pd.DataFrame(out)


_BOOKS: dict = {}


def _book(pid: int) -> str:
    if not _BOOKS:
        s = pd.read_csv(DATA / "sample_split.csv")
        _BOOKS.update(zip(s.PageID.astype(int), s.book))
    return _BOOKS[pid]


def grounded_f1(pairs: pd.DataFrame, g: pd.DataFrame, rng) -> pd.DataFrame:
    strict = g[g.adjudication != "ambiguous"]
    rows = []
    for pid in sorted(set(g.page_id)):
        p = pairs[pairs.page_id == pid]
        tp = int(((p.iou.fillna(0) >= HIT) & p.gold_key.notna() & ~p.on_ambiguous).sum())
        n_pred = int((~p.on_ambiguous).sum())
        rows.append({"page_id": pid, "book": _book(pid), "tp": tp, "fp": n_pred - tp,
                     "fn": int((strict.page_id == pid).sum()) - tp})
    by = pd.DataFrame(rows)
    out = []
    for book, d in by.groupby("book"):
        def f1(x):
            tp, fp, fn = x.tp.sum(), x.fp.sum(), x.fn.sum()
            return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else float("nan")
        bs = [f1(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(2000)]
        out.append({"book": book, "pages": len(d), "tp": int(d.tp.sum()), "fp": int(d.fp.sum()),
                    "fn": int(d.fn.sum()), "grounded_value_F1": round(f1(d), 3),
                    "lo": round(float(np.nanpercentile(bs, 2.5)), 3), "hi": round(float(np.nanpercentile(bs, 97.5)), 3)})
    return pd.DataFrame(out)


def controlled(pairs: pd.DataFrame, subs: dict) -> pd.DataFrame:
    v = pairs[pairs.gold_key.notna() & ~pairs.on_ambiguous].copy()
    v["book"] = v.page_id.map(_book)
    groups = {"all": v} | {name: v[v.gold_key.isin(keys)] for name, keys in subs.items()}
    out = []
    for name, d in groups.items():
        for book, x in [("both", d)] + list(d.groupby("book")):
            boxed = x[x.n_boxes > 0]
            out.append({"subset": name, "book": book, "value_correct": len(x),
                        "coverage": round(len(boxed) / len(x), 3) if len(x) else None,
                        "strict_hit_among_boxed": round((boxed.iou >= HIT).mean(), 3) if len(boxed) else None,
                        "wrong_box_rate": round((boxed.iou < WRONG).mean(), 3) if len(boxed) else None,
                        "hit_among_all": round((x.iou.fillna(0) >= HIT).mean(), 3) if len(x) else None,
                        "box_missing": int((x.box_status == "text_verified_box_missing").sum()),
                        "box_ambiguous": int((x.box_status == "box_ambiguous").sum())})
    return pd.DataFrame(out)


# ---------------------------------------------------------------- freeze
def _sha(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def freeze() -> None:
    if FREEZE.exists():
        sys.exit(f"{FREEZE} exists; a freeze is not redone.")
    FREEZE.parent.mkdir(parents=True, exist_ok=True)
    FREEZE.write_text(json.dumps({"frozen_at": pd.Timestamp.now(tz="UTC").isoformat(),
                                  "threshold": THRESHOLD, "hit": HIT, "wrong": WRONG,
                                  "opus_run": OPUS_RUN, "v3_run": V3_RUN,
                                  "files": {p: _sha(p) for p in FROZEN}}, indent=1))
    print("wrote", FREEZE)


def verify() -> bool:
    f = json.loads(FREEZE.read_text())
    changed = [p for p, h in f["files"].items() if _sha(p) != h]
    print("changed since the freeze:", changed or "nothing")
    return not changed


def run() -> None:
    if not verify():
        sys.exit("Frozen files changed; not scoring.")
    g, gb = gold_mentions(), gold_boxes()
    subs = subsets(g)
    rng = np.random.default_rng(20261201)
    routes = {"R1_opus_V3_image": v3_predictions(),
              "R3c_opusG1_dots_nano_anchor": controlled_predictions("nano"),
              "R4c_opusG1_dots_hocr_anchor": controlled_predictions("hocr")}
    OUT.mkdir(parents=True, exist_ok=True)
    gf, cf = [], []
    for name, pred in routes.items():
        pr = pair(pred, g, gb)
        pr.assign(route=name).to_csv(OUT / f"test_pairs_{name}.csv", index=False)
        gf.append(grounded_f1(pr, g, rng).assign(route=name))
        cf.append(controlled(pr, subs).assign(route=name))
    gf, cf = pd.concat(gf), pd.concat(cf)
    gf.to_csv(OUT / "test_grounded_f1.csv", index=False)
    cf.to_csv(OUT / "test_controlled_boxes.csv", index=False)
    lines = ["# Level 3 grounding, test pages (exploratory)", "",
             "Gold: the author's boxes on blank scans (350 primary mentions). Union IoU >= 0.5 = right box. "
             "Plan frozen before these routes ran: `data/level3/FREEZE_level3.json`. "
             "R1 has no text positions; its values are paired with value-equal gold mentions by maximum IoU (in its favour).", "",
             "## Grounded value F1 (field + value + box right)", "", gf.to_markdown(index=False), "",
             "## Box quality on value-correct predictions", "",
             cf[cf.book == "both"].to_markdown(index=False), "", "Per book:", "",
             cf[cf.book != "both"].to_markdown(index=False), ""]
    (OUT / "TEST_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"freeze": freeze, "verify": verify, "run": run}[sys.argv[1]]()
