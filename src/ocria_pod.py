"""Level 3 route 2 on a GPU pod: OCRia-1 text and its own word positions (exploratory; runs on RunPod).

    python src/ocria_pod.py --out <dir>        # stage `ocria22` of rl/training/runpod/run_stage.sh

For each of the 22 sample pages (data/level3/pages.csv) the scan is downloaded from finebooks/bhl-impact-gt
(the same WebP as data/cache/images/, SHA-256 checked) and:
  1. OCRia-1 (llamaindex/OCRia-1, transformers, greedy, its shipped system prompt) transcribes it.
     -> <out>/ocria_text/<page>.txt, the raw answer byte for byte (positions below refer to it)
  2. ocria_grounding places every content word of that answer on the page from the model's attention
     (second, teacher-forced pass of the same weights), snapped to ink: page_words(). Docling's Heron
     detector gives the region items as in the package's own ground_layout().
     -> <out>/ocria_words/<page>.json  {answer_sha256, width, height, words: [[start, end, box|null]],
        items: [...]}
  3. Test pages only: the same attention pass over the dots.mocr text (data/sample/modern_dots-mocr), so the
     frozen Opus G1 extraction can take OCRia-1's grounding as its coordinate source (controlled metric).
     -> <out>/dots_words/<page>.json
No API calls; no gold is read. Licence: OCRia-1 Model and Code License (research use and publishing
evaluation results allowed); its code is downloaded, not copied into this repository.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HF = "https://huggingface.co/datasets/finebooks/bhl-impact-gt/resolve/main/"


def word_positions(g, image, answer: str, det) -> dict:
    from ocria_grounding.blocks import split_blocks
    from ocria_grounding.ground import units_for
    from ocria_grounding.layout import page_words, place
    blocks = split_blocks(answer)
    units, per_block = units_for(answer, blocks)
    w, h = image.size
    if not units:
        return {"width": w, "height": h, "words": [], "items": []}
    maps, grid, has = g.unit_maps(image, answer, units)
    info = page_words(image, answer, blocks, units, per_block, maps, grid, has)
    end_of = dict(units)
    words = []
    for f in info:
        for s, b in zip(f.get("starts", []), f.get("words", [])):
            words.append([s, end_of[s], [float(v) for v in b] if b is not None else None])
    items = place(answer, info, det(image)) if det is not None else []
    return {"answer_sha256": hashlib.sha256(answer.encode()).hexdigest(), "width": w, "height": h,
            "words": words, "items": items}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--model-dir", default="/workspace/OCRia-1")
    ap.add_argument("--max-new-tokens", type=int, default=8192)
    a = ap.parse_args()
    out = Path(a.out)
    sys.path.insert(0, a.model_dir)  # the downloaded repository holds ocria_grounding/
    import requests
    from PIL import Image
    from ocria_grounding import load, load_detector, transcribe
    g = load(a.model_dir)
    det = load_detector()
    pages = list(csv.DictReader(open(ROOT / "data" / "level3" / "pages.csv")))
    for d in ("ocria_text", "ocria_words", "dots_words"):
        (out / d).mkdir(parents=True, exist_ok=True)
    log = []
    for p in pages:
        pid = p["PageID"]
        raw = requests.get(HF + p["file_name"], timeout=120).content
        assert hashlib.sha256(raw).hexdigest() == p["webp_sha256"], f"image differs for {pid}"
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        t0 = time.perf_counter()
        answer = transcribe(g, image, max_new_tokens=a.max_new_tokens)
        t1 = time.perf_counter()
        (out / "ocria_text" / f"{pid}.txt").write_bytes(answer.encode("utf-8"))
        wp = word_positions(g, image, answer, det)
        (out / "ocria_words" / f"{pid}.json").write_text(json.dumps(wp))
        t2 = time.perf_counter()
        rec = {"page_id": pid, "split": p["split"], "chars": len(answer), "transcribe_s": round(t1 - t0, 1),
               "ground_s": round(t2 - t1, 1), "words": len(wp["words"]),
               "words_boxed": sum(w[2] is not None for w in wp["words"])}
        if p["split"] == "test":
            dots = (ROOT / "data" / "sample" / "modern_dots-mocr" / f"{pid}.txt").read_text(encoding="utf-8")
            dw = word_positions(g, image, dots, det)
            (out / "dots_words" / f"{pid}.json").write_text(json.dumps(dw))
            rec["dots_ground_s"] = round(time.perf_counter() - t2, 1)
            rec["dots_words_boxed"] = f"{sum(w[2] is not None for w in dw['words'])}/{len(dw['words'])}"
        log.append(rec)
        print(json.dumps(rec), flush=True)
        (out / "ocria_log.json").write_text(json.dumps(log, indent=1))
    print("done", len(log))


if __name__ == "__main__":
    main()
