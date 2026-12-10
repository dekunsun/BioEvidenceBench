"""Bencao gangmu test set: import the author's delivery, run the frozen pipeline on the eight test
half-leaves, score once and report H1-H5 (docs/notes/bencao_prereg.md).

    python src/bencao_test_run.py import <delivery folder>      # pages/<half-leaf>.json as saved by the labelling page
    python src/bencao_test_run.py import                        # the 2026-12-10 delivery: chat lists + page snapshot
    python src/bencao_test_run.py fetch                         # full-size scans for the OCR steps
    python src/bencao_test_run.py ocr-claude --model claude-opus-5-5 --max-usd 1     # paid; needs the author's go-ahead
    python src/bencao_test_run.py ocr-paddle                    # local, in the PaddleOCR environment
    python src/bencao_test_run.py extract --text verified_plain --max-usd 1          # paid; needs the author's go-ahead
    python src/bencao_test_run.py score <run folder>
    python src/bencao_test_run.py report <reference run> <opus-OCR run> <haiku-OCR run> <paddleocr run>
    python src/bencao_test_run.py report --dev <the four dev runs> --out <folder>    # check of this script on dev pages

Nothing frozen is edited. The frozen scripts name the six dev half-leaves and the dev gold file inside
their code, so this wrapper calls their own functions with two module values swapped for the length of
the call: the page list, and the project root they read the gold file from and write result folders to
(a temporary folder holding a copy of the test gold under the dev gold's file name). Prompt, schema,
locator, scorer, OCR prompts and settings are the frozen ones, called as they are. Result folders are moved
to results/ afterwards; tables the frozen code writes to results/bencao_pilot/ go to results/bencao_test/.

Order (frozen plan, section 3): import and commit the delivery first; OCR and extraction only with the
author's go-ahead (cap $4 in total); score once; report everything whatever the result.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "data" / "bencao"
OUT = ROOT / "results" / "bencao_test"
TEST_GOLD = ROOT / "gold" / "gold_mentions_bencao_gloria_test.csv"
DEV_GOLD = ROOT / "gold" / "gold_mentions_bencao_gloria.csv"
GOLD_COLS = ["page_id", "line", "start", "end", "field", "text", "scan_text", "restored_form", "normalization_type",
             "restoration_evidence", "qualifier", "notes", "adjudication", "guide_version", "later_rule"]
FIELDS = {"taxon", "person", "locality", "cited_work", "substance"}


def test_pages() -> pd.DataFrame:
    return pd.read_csv(DATA / "test_pages.csv")


# ---------------------------------------------------------------- the author's delivery
def gold_rows(page_id: str, lines: list[str], labels: list[dict]) -> list[dict]:
    """Labels as saved by the page ({l: line, s: start in the line, t: text, f: field, p: needs an expert})
    -> gold rows with offsets in the half-leaf's text (lines joined by a newline), as in the dev gold: a name
    split by a column break keeps the newline in `text` and its `end` counts it."""
    text = "\n".join(lines)
    starts = [sum(len(x) + 1 for x in lines[:k]) for k in range(len(lines))]
    rows = []
    for b in sorted(labels, key=lambda b: (b["l"], b["s"])):
        if b["f"] not in FIELDS or not 1 <= b["l"] <= len(lines):
            raise SystemExit(f"{page_id}: label outside the page or unknown field: {b}")
        s = starts[b["l"] - 1] + b["s"]
        e = s + len(b["t"])
        if text[s:e] != b["t"]:
            raise SystemExit(f"{page_id} line {b['l']}: label text {b['t']!r} is not at its place ({text[s:e]!r})")
        rows.append({"page_id": page_id, "line": b["l"], "start": s, "end": e, "field": b["f"], "text": b["t"],
                     "adjudication": "expert_pending" if b.get("p") else "", "guide_version": "v0.5"})
    for a, b in zip(rows, rows[1:]):
        if b["start"] < a["end"]:
            raise SystemExit(f"{page_id}: overlapping labels {a['text']!r} and {b['text']!r}")
    return rows


# Typed forms that differ from the confirmed line only in glyph are placed on the line's own characters
# (the author, 2026-12-10, "按你的建议来"; gold/received/2026-12-10_bencao_test_list_decisions.md).
# 胤 stands for both 𦙍 and Kanripo's out-of-Unicode mark 〓 (her note on 036-10a, "用的都是 胤").
LIST_FOLD = {"黃": "黄", "柳": "栁", "錄": "録", "別": "别", "陝": "陜", "鳧": "鳬", "殼": "殻", "淫": "滛", "胤": "𦙍〓"}
LIST_FIELDS = {"药名": "taxon", "人名": "person", "地名": "locality", "书名": "cited_work", "矿物等": "substance"}
LIST_MINUTES = 10      # her estimate for writing one list ("10分钟一页吧大概")


def place_list(page_id: str, lines: list[str], rows: list[list[str]]) -> list[dict]:
    """Rows of a chat list (line or "a–b", text as typed, field[+需专家]) -> labels as the page saves them.
    The text is searched in the confirmed line (both lines for "a–b", the name then crossing the column
    break); repeated texts take the first occurrence not yet taken, in list order; glyph-only differences
    follow LIST_FOLD. A row that cannot be placed stops the import (it is asked back, never guessed)."""
    import itertools
    taken, labels = set(), []
    for r in rows:
        if not r or not r[0].strip():
            continue                                   # empty rows she left for lines with nothing to list
        ln, typed, field = (x.strip() for x in r[:3])
        a, b = (int(x) for x in (ln.replace("–", "-").split("-") * 2)[:2]) if "-" in ln.replace("–", "-") else (int(ln), int(ln))
        expert = "需专家" in field
        f = LIST_FIELDS.get(field.replace("需专家", "").replace("+", "").strip())
        if f is None:
            raise SystemExit(f"{page_id}: unknown field {field!r}")
        seg = "\n".join(lines[a - 1:b])
        variants = ["".join(v) for v in itertools.product(*[LIST_FOLD.get(c, c) for c in typed])]
        cands = [v if a == b else v[:i] + "\n" + v[i:] for v in variants for i in ([0] if a == b else range(1, len(v)))]
        hits = sorted((i, c) for c in cands for i in range(len(seg)) if seg.startswith(c, i))
        free = [(i, c) for i, c in hits if not any((a, j) in taken for j in range(i, i + len(c)))]
        if not free:
            raise SystemExit(f"{page_id} line {ln}: {typed!r} not found in the confirmed line")
        i, c = free[0]
        taken.update((a, j) for j in range(i, i + len(c)))
        labels.append({"l": a, "s": i, "t": c, "f": f, "p": expert})
    return labels


def list_delivery() -> dict:
    """The eight half-leaves as archived on 2026-12-10: 036-46b from the label page's snapshot, the other
    seven from the chat lists and the page's stored state (confirmed lines) saved with each list."""
    import csv
    rec = ROOT / "gold" / "received"
    docs = {}
    for pb in test_pages().half_leaf:
        folder = rec / f"2026-12-10_bencao_test_{pb}_list"
        if folder.exists():
            d = json.loads((folder / f"{pb}_page_state.json").read_text(encoding="utf-8"))
            d = d.get("data", d)
            with open(folder / f"{pb}_list.tsv", encoding="utf-8") as fh:
                rows = list(csv.reader(fh, delimiter="\t"))[1:]
            d["labels"] = place_list(pb, [str(x) for x in d["lines"]], rows)
            d["done"] = True
            d["sec_label"] = LIST_MINUTES * 60
            d["label_source"] = f"chat list ({folder.relative_to(ROOT)}); about {LIST_MINUTES} min, self-reported"
        else:
            f = rec / "2026-12-10_bencao_test_tool_snapshot" / f"{pb}.json"
            d = json.loads(f.read_text(encoding="utf-8"))
            d = d.get("data", d)
            d["label_source"] = f"label page ({f.relative_to(ROOT)}); active time recorded by the page"
        docs[pb] = d
    return docs


def import_delivery(folder: str | None) -> None:
    """Delivery (archived unchanged, committed first) -> the test reference text, the scan-check record, the
    test gold and the time log. Stops if a half-leaf is missing, unconfirmed or not finished.
    folder None = the 2026-12-10 list delivery (list_delivery)."""
    pages = test_pages()
    listed = list_delivery() if folder is None else {}
    docs, problems = {}, []
    for pb in pages.half_leaf:
        if folder is None:
            d = listed[pb]
        else:
            f = Path(folder) / "pages" / f"{pb}.json"
            if not f.exists():
                problems.append(f"{pb}: no saved document")
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            d = d.get("data", d)
        kan = (DATA / "kanripo_plain" / f"{pb}.txt").read_text(encoding="utf-8").split("\n")
        if len(d.get("lines", [])) != len(kan):
            problems.append(f"{pb}: {len(d.get('lines', []))} lines, expected {len(kan)}")
        if not d.get("checked"):
            problems.append(f"{pb}: text not confirmed against the scan")
        if not d.get("done"):
            problems.append(f"{pb}: not marked as finished")
        docs[pb] = (d, kan)
    rows_of = {} if problems else {pb: gold_rows(pb, [str(x) for x in d["lines"]], d.get("labels", [])) for pb, (d, _) in docs.items()}
    if problems:
        raise SystemExit("delivery not complete:\n  " + "\n  ".join(problems))
    check, gold, times, status = [], [], [], []
    (DATA / "verified_plain").mkdir(exist_ok=True)
    for pb, (d, kan) in docs.items():
        lines = [str(x) for x in d["lines"]]
        (DATA / "verified_plain" / f"{pb}.txt").write_text("\n".join(lines), encoding="utf-8")
        notes = d.get("notes") or [""] * len(lines)
        changed = 0
        for i, (k, v) in enumerate(zip(kan, lines), 1):
            changed += k != v
            check.append({"half_leaf": pb, "line": i, "kanripo_text": k, "verified_text": v, "changed": k != v, "note": notes[i - 1]})
        gold += rows_of[pb]                    # every label checked before anything is written
        times.append({"half_leaf": pb, "minutes_approx": round((d.get("sec_check", 0) + d.get("sec_label", 0)) / 60),
                      "reported": str(d.get("saved_at", ""))[:10],
                      "note": f"test set; scan check {round(d.get('sec_check', 0) / 60)} min (active time recorded by the labelling page), "
                              f"labelling {round(d.get('sec_label', 0) / 60)} min; {len(d.get('labels', []))} mentions; "
                              + d.get("label_source", "label page")})
        status.append({"half_leaf": pb, "status": "scan_verified",
                       "note": f"test set; {changed} of {len(lines)} lines corrected by the author in the labelling page"})
    pd.DataFrame(check).to_csv(DATA / "scan_verify_test.csv", index=False)
    pd.DataFrame(gold).reindex(columns=GOLD_COLS).fillna("").to_csv(TEST_GOLD, index=False)
    for path, new, key in ((DATA / "labelling_time.csv", times, "half_leaf"), (DATA / "scan_status.csv", status, "half_leaf")):
        old = pd.read_csv(path, keep_default_na=False)
        add = pd.DataFrame([r for r in new if r[key] not in set(old[key])])
        pd.concat([old, add]).to_csv(path, index=False)
    g = pd.DataFrame(gold)
    print(f"{len(docs)} half-leaves; {int(pd.DataFrame(check).changed.sum())} lines corrected; {len(g)} mentions "
          f"({int((g.adjudication == 'expert_pending').sum()) if len(g) else 0} need an expert)")
    if len(g):
        print(g.groupby(["page_id", "field"]).size().unstack(fill_value=0).to_string())


# ---------------------------------------------------------------- frozen code on the test pages
@contextmanager
def view(pages: list[str], gold: Path, out: Path):
    """The frozen extractor and the post-freeze analysis module see `pages` and `gold` for the length of the
    block. Run folders they create are moved to results/; their tables go to `out`."""
    import bencao_analysis as ba
    import bencao_extract as bx
    shadow = Path(tempfile.mkdtemp(prefix="bencao_view_"))
    (shadow / "gold").mkdir()
    shutil.copyfile(gold, shadow / "gold" / DEV_GOLD.name)
    (shadow / "results" / "bencao_pilot").mkdir(parents=True)
    saved = (bx.ROOT, bx.PAGES, ba.ROOT, ba.PAGES)
    bx.ROOT = ba.ROOT = shadow
    bx.PAGES = ba.PAGES = list(pages)
    try:
        yield bx, ba
    finally:
        bx.ROOT, bx.PAGES, ba.ROOT, ba.PAGES = saved
        out.mkdir(parents=True, exist_ok=True)
        for f in (shadow / "results" / "bencao_pilot").iterdir():
            shutil.move(str(f), str(out / f.name))
        for d in (shadow / "results").iterdir():
            if d.name != "bencao_pilot":
                shutil.move(str(d), str(ROOT / "results" / d.name))
        shutil.rmtree(shadow)


def stamp_run(run: Path, what: str, approved: str) -> None:
    """The frozen scripts write `dev` and the dev approval into config.json; the facts of this run go beside it."""
    (run / "test_run.json").write_text(json.dumps({
        "test_set": True, "half_leaves": list(test_pages().half_leaf), "what": what, "approved": approved,
        "plan": "docs/notes/bencao_prereg.md (frozen 2026-12-03)", "freeze": "data/bencao/FREEZE_bencao.json",
        "note": "config.json is written by the frozen script: its `dev` flag and `approved` text describe the dev runs"},
        ensure_ascii=False, indent=1), encoding="utf-8")


def fetch() -> None:
    from bencao_pilot import IA, get
    for r in test_pages().itertuples():
        get(f"https://archive.org/download/{IA}/page/n{r.ia_image_n}.jpg", ROOT / "data" / "cache" / "bencao" / "full" / f"{r.half_leaf}.jpg")
    print("full-size scans in data/cache/bencao/full")


def ocr_claude(model: str, max_usd: float, approved: str) -> None:
    import bencao_ocr_claude as oc
    shadow = Path(tempfile.mkdtemp(prefix="bencao_ocr_"))
    test_pages().to_csv(shadow / "pilot_pages.csv", index=False)
    short = model.removeprefix("claude-").rsplit("-", 2)[0]
    (DATA / f"claude_{short}").mkdir(exist_ok=True)
    for sub in ("kanripo_plain", f"claude_{short}"):
        (shadow / sub).symlink_to(DATA / sub, target_is_directory=True)
    before = set((ROOT / "results").iterdir())
    saved, argv = oc.DATA, sys.argv
    oc.DATA, sys.argv = shadow, ["bencao_ocr_claude.py", "--model", model, "--max-usd", str(max_usd)]
    try:
        oc.main()
    finally:
        oc.DATA, sys.argv = saved, argv
        shutil.rmtree(shadow)
    for run in set((ROOT / "results").iterdir()) - before:
        stamp_run(run, f"OCR of the eight test scans by {model}", approved)


def ocr_paddle(approved: str) -> None:
    import bencao_ocr_paddle as op
    before = set((ROOT / "results").iterdir())
    saved = op.PAGES
    op.PAGES = list(test_pages().half_leaf)
    try:
        op.run()
        run = (set((ROOT / "results").iterdir()) - before).pop()
        op.assemble(str(run))
    finally:
        op.PAGES = saved
    stamp_run(run, "PaddleOCR of the eight test scans (local, frozen settings)", approved)


def extract(text: str, max_usd: float, approved: str) -> None:
    before = set((ROOT / "results").iterdir())
    with view(list(test_pages().half_leaf), TEST_GOLD, OUT) as (bx, _):
        bx.run("claude-opus-5-5", max_usd, text)
    for run in set((ROOT / "results").iterdir()) - before:
        stamp_run(run, f"frozen extraction on {text}", approved)
        print(run)


def score(run: str) -> None:
    with view(list(test_pages().half_leaf), TEST_GOLD, OUT) as (bx, _):
        bx.score(str(Path(run).resolve()))


# ---------------------------------------------------------------- report
def report(runs: list[str], dev: bool, out: Path) -> None:
    import numpy as np
    runs = [Path(r).resolve() for r in runs]
    pages = None if dev else test_pages()
    import bencao_extract as bx0
    page_ids = list(bx0.PAGES) if dev else list(pages.half_leaf)
    gold_path = DEV_GOLD if dev else TEST_GOLD
    gold = pd.read_csv(gold_path, keep_default_na=False)
    with view(page_ids, gold_path, out) as (bx, ba):
        if not dev:
            for r in runs:
                bx.score(str(r))
        bx.summary([str(r) for r in runs])
        bx.loss_breakdown()
        ba.bootstrap([str(r) for r in runs])
        texts = [json.loads((r / "config.json").read_text(encoding="utf-8")).get("text", "verified_plain") for r in runs]
        pv = json.loads((runs[0] / "config.json").read_text(encoding="utf-8"))["prompt_version"].split("-")[1]
        groups = {"all": page_ids}
        if not dev:
            groups |= {v: list(pages[pages.volume == v].half_leaf) for v in pages.volume.unique()}
        by_group, later = [], []
        for t, r in zip(texts, runs):
            pred = pd.read_csv(r / "mentions.csv", keep_default_na=False)
            ok = pred[pred.status.str.startswith("ok")]
            for name, ids in groups.items():
                bx.PAGES = ids
                sc = {x["field"]: x for x in bx.value_scores(ok, gold)}["ALL_PRIMARY"]
                by_group.append({"text": t, "pages": name, "n_pages": len(ids), "tp": sc["tp"], "fp": sc["fp"], "fn": sc["fn"], "value_f1": round(sc["f1"], 3)})
            bx.PAGES = page_ids
            if (gold.later_rule != "").any():
                g2 = gold.copy()
                g2.loc[g2.later_rule != "", "adjudication"] = "expert_pending"
                sc = {x["field"]: x for x in bx.value_scores(ok, g2)}["ALL_PRIMARY"]
                later.append({"text": t, "value_f1_later_rule_rows_optional": round(sc["f1"], 3)})
        bx.PAGES = page_ids
    s = pd.read_csv(out / f"ocr_to_extraction_{pv}.csv").set_index("text")
    loss = pd.read_csv(out / "name_loss_by_text.csv").set_index("text")
    boot = pd.read_csv(out / f"value_f1_bootstrap_{pv}.csv").set_index("text")
    pd.DataFrame(by_group).to_csv(out / "value_f1_by_volume.csv", index=False)
    ev = []
    for t, r in zip(texts, runs):
        m = pd.read_csv(r / "mentions.csv", keep_default_na=False)
        ev.append({"text": t, "quotes": len(m), "invalid": int((m.status == "invalid_evidence").sum()),
                   "invalid_share": round(float((m.status == "invalid_evidence").mean()), 4) if len(m) else 0.0})
    ev = pd.DataFrame(ev).set_index("text")
    ev.to_csv(out / "invalid_evidence.csv")

    ocr = [t for t in texts if t != "verified_plain"]
    f1, kept = s.ALL_PRIMARY_value_f1, s.share
    order_f1 = sorted(ocr, key=lambda t: -f1[t])
    order_kept = sorted(ocr, key=lambda t: -kept[t])
    lost = lambda t: int(loss.total[t] - loss.intact[t])
    norm_share = lambda t: loss.normalised_form[t] / lost(t) if lost(t) else float("nan")
    order_loss = lambda t: int(loss.found_elsewhere[t] + loss.split_or_reordered[t])
    gap = float(s.share_folded["claude_opus"] - s.share["claude_opus"])
    H = [
        ("H1", "value F1 on the scan-verified reference ≥ 0.90", f"{f1['verified_plain']:.3f} [{boot.ci_low['verified_plain']:.3f}, {boot.ci_high['verified_plain']:.3f}]",
         f1["verified_plain"] >= 0.90),
        ("H2", "order of the three OCR texts by names intact = order by value F1, and Opus OCR highest",
         "names intact: " + " > ".join(f"{t} {kept[t]:.3f}" for t in order_kept) + "; value F1: " + " > ".join(f"{t} {f1[t]:.3f}" for t in order_f1),
         order_f1 == order_kept and order_f1[0] == "claude_opus"),
        ("H3", "Opus OCR: names intact after folding − letter for letter ≥ 5 points",
         f"{s.share_folded['claude_opus']:.3f} − {s.share['claude_opus']:.3f} = {100 * gap:.1f} points", gap >= 0.05),
        ("H4", "normalised forms are a larger share of Haiku's lost names than of PaddleOCR's, and PaddleOCR loses more names to reading order",
         f"normalised share of lost names: Haiku {loss.normalised_form['claude_haiku']}/{lost('claude_haiku')} = {norm_share('claude_haiku'):.2f}, "
         f"PaddleOCR {loss.normalised_form['paddleocr']}/{lost('paddleocr')} = {norm_share('paddleocr'):.2f}; "
         f"lost to reading order: PaddleOCR {order_loss('paddleocr')}, Haiku {order_loss('claude_haiku')}",
         norm_share("claude_haiku") > norm_share("paddleocr") and order_loss("paddleocr") > order_loss("claude_haiku")),
        ("H5", "invalid quotes ≤ 1% of quotes on every text",
         "; ".join(f"{t} {ev.invalid[t]}/{ev.quotes[t]}" for t in texts), bool((ev.invalid_share <= 0.01).all())),
    ]
    hyp = pd.DataFrame([{"hypothesis": h, "statement": st, "observed": obs, "verdict": "not falsified" if ok else "falsified"} for h, st, obs, ok in H])
    hyp.to_csv(out / "hypotheses.csv", index=False)
    L = [f"# Bencao gangmu {'dev pages (check of the report script)' if dev else 'test set: results'}", "",
         f"Written by `python src/bencao_test_run.py report`. {len(page_ids)} half-leaves, {len(gold)} gold rows "
         f"({int((gold.adjudication == 'expert_pending').sum())} need an expert and are optional in scoring). Scored once with the frozen",
         "scorer (`data/bencao/FREEZE_bencao.json`); plan and thresholds in `docs/notes/bencao_prereg.md`.", "",
         "## Hypotheses", "", "| | Statement | Observed | Verdict |", "|---|---|---|---|"]
    L += [f"| {r.hypothesis} | {r.statement} | {r.observed} | **{r.verdict}** |" for r in hyp.itertuples()]
    L += ["", f"H2 compares three systems on {len(page_ids)} half-leaves: descriptive, not a significance test. It is scored as",
          "written in the frozen plan (strict order). Noted on 2026-12-07, before any test output existed: on the six dev",
          "pages the two orders already differ for Haiku OCR and PaddleOCR (names intact 0.694 and 0.684, value F1 0.683",
          "and 0.720), so a one-point difference between those two can decide H2.", "",
          "## Value F1 (primary fields, exact forms) and names intact", "",
          "| Text | Names intact | after folding | Value F1 | 95% interval (half-leaves resampled) | folded value F1 |", "|---|---|---|---|---|---|"]
    L += [f"| {t} | {s.share[t]:.3f} | {s.share_folded[t]:.3f} | {f1[t]:.3f} | [{boot.ci_low[t]:.3f}, {boot.ci_high[t]:.3f}] | {s.ALL_PRIMARY_value_folded_f1[t]:.3f} |" for t in texts]
    L += ["", "Per half-leaf value F1: " + "; ".join(f"{t}: {boot.per_page[t]}" for t in texts), ""]
    if not dev:
        g = pd.DataFrame(by_group)
        L += ["## Per volume", "", "| Text | " + " | ".join(groups) + " |", "|---|" + "---|" * len(groups)]
        L += [f"| {t} | " + " | ".join(f"{g[(g.text == t) & (g.pages == n)].value_f1.iloc[0]:.3f}" for n in groups) + " |" for t in texts]
        L += [""]
    if later:
        L += ["## Rows decided by a rule added after the prompt was fixed", "",
              "With those rows optional: " + "; ".join(f"{x['text']} {x['value_f1_later_rule_rows_optional']:.3f}" for x in later), ""]
    L += ["## Why names were lost in each OCR text", "", "| Text | " + " | ".join(loss.columns) + " |", "|---|" + "---|" * len(loss.columns)]
    L += [f"| {t} | " + " | ".join(str(loss.loc[t, c]) for c in loss.columns) + " |" for t in loss.index]
    L += ["", "Files: `hypotheses.csv`, `value_f1_by_volume.csv`, `invalid_evidence.csv`, and the frozen code's own tables "
          f"(`ocr_to_extraction_{pv}.csv`, `name_loss_by_text.csv`, `name_loss_cases.csv`, `value_f1_bootstrap_{pv}.csv`).", ""]
    (out / "REPORT.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["import", "fetch", "ocr-claude", "ocr-paddle", "extract", "score", "report"])
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--text", default="verified_plain")
    ap.add_argument("--max-usd", type=float, default=1.0)
    ap.add_argument("--approved", default="", help="the author's go-ahead, date and words, written into test_run.json")
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.cmd in ("ocr-claude", "ocr-paddle", "extract") and not a.approved:
        raise SystemExit("--approved is required: the author's go-ahead for the test run (date and her words)")
    if a.cmd == "import":
        import_delivery(a.paths[0] if a.paths else None)
    elif a.cmd == "fetch":
        fetch()
    elif a.cmd == "ocr-claude":
        ocr_claude(a.model, a.max_usd, a.approved)
    elif a.cmd == "ocr-paddle":
        ocr_paddle(a.approved)
    elif a.cmd == "extract":
        extract(a.text, a.max_usd, a.approved)
    elif a.cmd == "score":
        score(a.paths[0])
    else:
        report(a.paths, a.dev, Path(a.out))
