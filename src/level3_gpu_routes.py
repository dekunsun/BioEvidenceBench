"""Level 3 routes that needed the GPU pod: score them with the frozen scorer's functions (exploratory).

    python src/level3_gpu_routes.py import <pod run dir>   # OCRia-1 text -> data/text/modern_ocria-1/ + manifest
    python src/level3_gpu_routes.py score <opus run id>    # after the Opus G1 run on modern_ocria-1 is unsealed

Routes (docs/notes/level3_plan.md, frozen in data/level3/FREEZE_level3.json):
  R2   OCRia-1 text, extracted by Opus with the frozen G1 prompt; boxes from OCRia-1's own attention
       word positions (ocria_grounding page_words, snapped to ink)
  R2c  the frozen Opus G1 extraction on dots.mocr; boxes from the same attention pass run over the dots.mocr
       text (controlled: same extraction as R3c and R4c, only the coordinate source differs)
  R3   OCRia-1 text, Opus G1; boxes from OCRia-nano-1 line boxes + local quote anchors (threshold 65)
Word boxes of a value are merged per printed line (words whose vertical centres lie within half a line
height of each other), as the anchors give one box per line. Pairing, F1, bootstrap and box metrics are the
frozen functions of src/level3_score.py, imported unchanged.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, ROOT  # noqa: E402
import level3_score as L  # noqa: E402
from score import page_text  # noqa: E402

VERSION = "modern_ocria-1"
POD_OUT = ROOT / "results" / "level3_anchor" / "ocria_pod"


def merge_lines(boxes: list) -> list:
    out = []
    for b in sorted(boxes, key=lambda b: ((b[1] + b[3]) / 2, b[0])):
        cy, h = (b[1] + b[3]) / 2, b[3] - b[1]
        for g in out:
            gy, gh = (g[1] + g[3]) / 2, g[3] - g[1]
            if abs(cy - gy) <= 0.5 * max(h, gh):
                g[0], g[1], g[2], g[3] = min(g[0], b[0]), min(g[1], b[1]), max(g[2], b[2]), max(g[3], b[3])
                break
        else:
            out.append(list(b))
    return out


def word_boxes(path: Path, text: str, start: int, end: int) -> tuple[str, list | None]:
    d = json.loads(path.read_text())
    assert d["answer_sha256"] == hashlib.sha256(text.encode()).hexdigest(), f"text differs from the grounded answer: {path}"
    ws = [w[2] for w in d["words"] if w[0] < end and w[1] > start]
    if not ws:
        return "no_word_in_span", None
    got = [b for b in ws if b is not None]
    if not got:
        return "text_verified_box_missing", None
    return "boxed", merge_lines(got)


def import_pod(run_dir: str) -> None:
    run = Path(run_dir)
    POD_OUT.mkdir(parents=True, exist_ok=True)
    with tarfile.open(run / "ocria_out.tar.gz") as t:
        t.extractall(POD_OUT, filter="data")
    out = DATA / "text" / VERSION
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for f in sorted((POD_OUT / "ocria_text").glob("*.txt")):
        b = f.read_bytes()
        (out / f.name).write_bytes(b)
        rows.append({"page_id": int(f.stem), "version": VERSION, "chars": len(b.decode()),
                     "sha256": hashlib.sha256(b).hexdigest(), "finish_reason": "", "error": "",
                     "model": "llamaindex/OCRia-1", "model_revision": "", "licence": "OCRia-1 Model and Code License",
                     "source": f"GPU pod run {run.name} (src/ocria_pod.py)"})
    pd.DataFrame(rows).to_csv(DATA / "text" / f"manifest_{VERSION}.csv", index=False)
    print(f"{len(rows)} pages -> {out}")


def predictions(run: str, version: str, source: str) -> pd.DataFrame:
    from anchor_boxes import locate
    m = pd.read_csv(ROOT / "results" / run / "test_mentions.csv", dtype=str, keep_default_na=False)
    m = m[(m.version == version) & (m.condition == "G1") & m.field.isin(L.PRIMARY)].copy()
    m["page_id"] = m.page_id.astype(int)
    rows = []
    for pid in sorted(m.page_id.unique()):
        text = page_text(version, pid)
        items = L.nano_items(pid) if source == "nano" else None
        wfile = POD_OUT / ("ocria_words" if version == VERSION else "dots_words") / f"{pid}.json"
        for r in m[m.page_id == pid].itertuples():
            status, boxes = "no_position", None
            if r.start != "":
                s, e = int(r.start), int(r.end)
                if source == "nano":
                    res = locate(text, s, e, items, threshold=L.THRESHOLD)
                    status = res["status"]
                    boxes = [list(b) for b in res["boxes"]] if status == "boxed" else None
                else:
                    status, boxes = word_boxes(wfile, text, s, e)
            rows.append({"page_id": pid, "field": r.field, "value": r.value, "start": r.start, "end": r.end,
                         "version": version, "box_status": status, "boxes": boxes})
    return pd.DataFrame(rows)


def score(opus_run: str) -> None:
    if not L.verify():
        sys.exit("Frozen files changed; not scoring.")
    g, gb = L.gold_mentions(), L.gold_boxes()
    subs = L.subsets(g)
    rng = np.random.default_rng(20261201)
    routes = {"R2_ocria_text_ocria_attention": predictions(opus_run, VERSION, "attention"),
              "R2c_opusG1_dots_ocria_attention": predictions(L.OPUS_RUN, "modern_dots-mocr", "attention"),
              "R3_ocria_text_nano_anchor": predictions(opus_run, VERSION, "nano")}
    gf, cf = [], []
    for name, pred in routes.items():
        pr = L.pair(pred, g, gb)
        pr.assign(route=name).to_csv(L.OUT / f"test_pairs_{name}.csv", index=False)
        gf.append(L.grounded_f1(pr, g, rng).assign(route=name))
        cf.append(L.controlled(pr, subs).assign(route=name))
    gf = pd.concat([pd.read_csv(L.OUT / "test_grounded_f1.csv")] + gf)
    cf = pd.concat([pd.read_csv(L.OUT / "test_controlled_boxes.csv")] + cf)
    gf.to_csv(L.OUT / "test_grounded_f1_all.csv", index=False)
    cf.to_csv(L.OUT / "test_controlled_boxes_all.csv", index=False)
    lines = ["# Level 3 grounding, test pages, all routes (exploratory)", "",
             f"GPU routes scored with the frozen functions of `src/level3_score.py`; Opus G1 on OCRia-1 text: `results/{opus_run}`. "
             "R1 is paired by maximum IoU (in its favour). R2c, R3c and R4c share one extraction (frozen Opus G1 on dots.mocr).", "",
             "## Grounded value F1 (field + value + box right)", "", gf.to_markdown(index=False), "",
             "## Box quality on value-correct predictions (both books)", "", cf[cf.book == "both"].to_markdown(index=False), "",
             "Per book:", "", cf[cf.book != "both"].to_markdown(index=False), ""]
    (L.OUT / "TEST_REPORT_ALL.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"import": import_pod, "score": score}[sys.argv[1]](sys.argv[2])
