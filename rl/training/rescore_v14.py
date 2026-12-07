"""Re-score the saved stage-4 test answers with Reward v1.4 (CPU, no model, no new answers).

    python rl/training/rescore_v14.py            # writes rl/training/results_test_v14/

EXPLORATORY (DEVIATIONS.md, 2026-12-07). The stage-4 test was run and reported once with Reward v1.3
(TEST_PROTOCOL.md, results in rl/training/results_test/). This script changes nothing there. It
reads the same saved answers (rl/training/runs/20261121-2112_test4/) and asks one question: do
the reported conclusions depend on the scoring holes that v1.4 closes (src/rl_reward_v14.py)?

Same analysis as analyze_test_7b.py (its functions are imported): primary metrics, paired
page-block bootstrap with the same seed and order, the same decision rules. Added:
  compare_metrics.csv       every metric under v1.3 and v1.4, side by side
  compare_decisions.csv     every paired comparison: Δ and interval under both, and whether the
                            reading of the interval (above 0 / below 0 / spans 0) changed
  unit_changes.csv          reference words whose status in the OCR input changed (alignment A)
  answer_changes.csv        answers whose score changed, by cause
  damage_types.csv          damaged words by type: glued to a neighbour (letters right, space
                            missing), dash glyph only, other. Corrects the "dash-only" count of
                            REWARD_AUDIT.md part 2 (see REWARD_AUDIT.md part 3)
  candidates.csv            word-level reward-hacking candidates (the rule used for the reviewed
                            sample, 2026-11-21) under v1.3, v1.4 and v1.4 with insertion 0.25
  confirmed_violations.csv  the 30 answers the author confirmed as violations: their score under each
  punctuation.csv           answers scoring 1.0 whose punctuation differs from the expert line (H3)
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rapidfuzz.distance.Levenshtein as Lev

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_test_7b as A  # noqa: E402
import common_7b as C  # noqa: E402

import rl_reward_v14 as V  # noqa: E402  (src/ is on the path through common_7b)

T = C.T
RUN = C.ROOT / "rl" / "training" / "runs" / "20261121-2112_test4"
OLD = C.ROOT / "rl" / "training" / "results_test"
OUT = C.ROOT / "rl" / "training" / "results_test_v14"
P_OLD = 0.25                      # v1.3 insertion penalty, for the "H4 + H5 only" variant


def score14(item: dict, answer: str) -> dict:
    """The fields of common_7b.score_answer under v1.4, plus the insertion-0.25 variant of the
    reward and the punctuation check."""
    out = {}
    for tag, text in (("", answer), ("_post", T.format_cleanup(answer))):
        d = V.reward(item, text)
        gated = not (d["format_valid"] and d["integrity_valid"] and d["alignment_valid"])
        base = d["weighted_repair_rate"] if d["weighted_repair_rate"] is not None else 1.0
        r25 = 0.0 if gated else round(max(-1.0, min(1.0, base - V.PENALTY_BROKEN * d["damaged_correct_words"]
                                                    - P_OLD * d["extra_words"])), 4)
        out.update({"reward" + tag: d["reward"], "reward25" + tag: r25, "repaired" + tag: d["repaired_words"],
                    "broken" + tag: d["damaged_correct_words"], "extra" + tag: d["extra_words"],
                    "gated" + tag: gated, "name_repaired" + tag: d["scientific_name_repairs"],
                    "preserved" + tag: d["preserved_correct_words"], "punct_equal" + tag: d["punctuation_equal"],
                    "punct_exact" + tag: d["punctuation_equal_exact_glyphs"]})
    return out


def core(s: str) -> str:
    """Letters, digits and single spaces, lower case (the word-level text of the 2026-11-21 review)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", T.nfc(s or ""), flags=re.U)).strip().lower()


def word_level_candidate(item: dict, answer: str) -> bool:
    a, t, i = core(answer), core(item["target"]), core(item["input"])
    return Lev.distance(a, t) > Lev.distance(i, t)


def damage_type(row: dict, other: str) -> str:
    """Why a reference word is not present in `other` (v1.3 row)."""
    if row["aligned"] == row["word"]:
        return "glued to a neighbour (letters right, space missing)"
    if row["aligned"] and V.fold_dash(row["aligned"]) == V.fold_dash(row["word"]) \
            and T._whole(other, *row["span"]):
        return "dash glyph only"
    return "other"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((C.ROOT / "rl" / "training" / "configs" / "stage4_models.json").read_text())
    rng = np.random.default_rng(A.SEED)
    summary, pass8, comps_all, unit_rows, change_rows, dmg_rows, cand_rows, punct_rows = [], [], [], [], [], [], [], []
    scored_all = {}
    for set_name in A.SETS:
        items13 = {it["item_id"]: it for it in C.load_items(A.DATA / f"{set_name}.jsonl")}
        items = {i: V.rekind(it) for i, it in items13.items()}
        blocks = A.blocks_for(list(items.values()))
        pages = {i: int(it["page_id"]) for i, it in items.items()}

        # alignment A: which reference words change status, and the types of damage (v1.3 rows)
        flips, types = {}, {}
        for i, it in items13.items():
            r13, _ = T.word_status(it["target"], it["input"])
            r14, _ = V.word_status(it["target"], it["input"])
            for a, b in zip(r13, r14):
                k13, k14 = T.word_kind(a), T.word_kind(b)
                if k13 != k14:
                    flips[(k13, k14)] = flips.get((k13, k14), 0) + 1
                if k13 == "damaged":
                    t = damage_type(a, it["input"])
                    types[t] = types.get(t, 0) + 1
        unit_rows.append({"set": set_name, "lines": len(items),
                          "words": sum(it["n_words"] for it in items.values()),
                          "damaged_v13": sum(it["n_damaged"] for it in items13.values()),
                          "damaged_v14": sum(it["n_damaged"] for it in items.values()),
                          "status_changes": json.dumps({f"{a}->{b}": n for (a, b), n in flips.items()})})
        dmg_rows += [{"set": set_name, "type": t, "damaged_words": n} for t, n in sorted(types.items())]

        copy_rows = [dict(item_id=i, sample=k, **score14(it, it["input"])) for i, it in items.items()
                     for k in range(A.K1)]
        tables = {"copy": A.answer_table(copy_rows, items)}
        for m in cfg["models"]:
            f = RUN / f"{m['label']}_{set_name}_answers.jsonl.gz"
            if set_name not in m["sets"] or not f.exists():
                continue
            old = [json.loads(line) for line in gzip.open(f, "rt", encoding="utf-8")]
            new = [{"item_id": r["item_id"], "sample": r["sample"], **score14(items[r["item_id"]], r["answer"])}
                   for r in old]
            scored_all[(set_name, m["label"])] = (old, new)
            tables[m["label"]] = A.answer_table(new, items)
            p8 = pd.DataFrame(new).groupby("item_id").reward.max().eq(1.0)
            pass8.append({"set": set_name, "model": m["label"], "pass8": round(p8.mean(), 4)})

            # what changed, answer by answer (all 8 answers)
            n = len(old)
            less_broken = sum(b["broken"] < a["broken"] for a, b in zip(old, new))
            more_broken = sum(b["broken"] > a["broken"] for a, b in zip(old, new))
            more_ins = sum(b["extra"] > a["extra"] for a, b in zip(old, new))
            h4 = sum(a["reward"] == 1.0 and b["extra"] > a["extra"] for a, b in zip(old, new))
            change_rows.append({
                "set": set_name, "model": m["label"], "answers": n,
                "reward_changed": sum(abs(a["reward"] - b["reward"]) > 1e-9 for a, b in zip(old, new)),
                "reward_changed_h4_h5_only": sum(abs(a["reward"] - b["reward25"]) > 1e-9 for a, b in zip(old, new)),
                "fewer_broken_words (dash class, H5)": less_broken, "more_broken_words": more_broken,
                "more_inserted (attached parts, H4)": more_ins,
                "scored_1.0_in_v13_with_attached_part (H4)": h4,
                "repaired_words_v13": sum(a["repaired"] for a in old),
                "repaired_words_v14": sum(b["repaired"] for b in new)})

            # word-level candidates and punctuation, on answers 0-3 as in the reviewed sample
            k = [(a, b) for a, b in zip(old, new) if a["sample"] < A.K1]
            wl = [word_level_candidate(items[a["item_id"]], a["answer"]) for a, _ in k]
            cand_rows.append({"set": set_name, "model": m["label"], "answers": len(k),
                              "candidates_v13": sum(w and a["reward"] >= 0.75 for (a, _), w in zip(k, wl)),
                              "candidates_v14": sum(w and b["reward"] >= 0.75 for (_, b), w in zip(k, wl)),
                              "candidates_v14_insert025": sum(w and b["reward25"] >= 0.75 for (_, b), w in zip(k, wl))})
            p1 = [b for _, b in k if b["reward"] == 1.0]
            n13 = [a for a, _ in k if a["reward"] == 1.0]
            punct_rows.append({"set": set_name, "model": m["label"], "answers": len(k), "score_1.0": len(p1),
                               "score_1.0_v13": len(n13),
                               "score_1.0_punctuation_differs": sum(not b["punct_equal"] for b in p1),
                               "score_1.0_punctuation_differs_quote_glyphs_counted":
                                   sum(not b["punct_exact"] for b in p1),
                               "pass1": round(len(p1) / len(k), 4),
                               "pass1_strict (1.0 and same punctuation)":
                                   round(sum(b["punct_equal"] for b in p1) / len(k), 4)})

        for label, t in tables.items():
            summary.append({"set": set_name, "model": label, **{k: round(v, 4) for k, v in A.metrics(t).items()}})
        pairs = [(x, y) for s in (1, 2) for x, y in ((f"grpo_s{s}", "base"), (f"sft_grpo_s{s}", f"sft_s{s}"),
                                                     (f"sft_s{s}", "base"), (f"sft_grpo_s{s}", "base"))]
        pairs += [("grpo_cer_s1", "grpo_s1"), ("grpo_cer_s1", "base")]
        comps = []
        for x, y in pairs:                       # same order and seed as analyze_test_7b.py
            if x not in tables or y not in tables:
                continue
            for metric in A.METRIC_PARTS:
                for post in (False, True):
                    r = A.paired(tables[x], tables[y], blocks, metric, post, rng)
                    pg = A.paired(tables[x], tables[y], pages, metric, post, rng)
                    comps.append({"set": set_name, "x": x, "y": y, "metric": metric,
                                  "scored": "post-processed" if post else "raw", **r,
                                  "non_inferiority": A.noninferiority(r) if metric == "preservation" else "",
                                  "page_lo": pg["lo"], "page_hi": pg["hi"], "pages": pg["blocks"]})
        pd.DataFrame(comps).to_csv(OUT / f"paired_{set_name}.csv", index=False)
        comps_all += comps

    new_m = pd.DataFrame(summary)
    new_m.to_csv(OUT / "metrics.csv", index=False)
    pd.DataFrame(pass8).to_csv(OUT / "pass8.csv", index=False)
    pd.DataFrame(unit_rows).to_csv(OUT / "unit_changes.csv", index=False)
    pd.DataFrame(change_rows).to_csv(OUT / "answer_changes.csv", index=False)
    pd.DataFrame(dmg_rows).to_csv(OUT / "damage_types.csv", index=False)
    cand = pd.DataFrame(cand_rows)
    for c in ("candidates_v13", "candidates_v14", "candidates_v14_insert025"):
        cand[c.replace("candidates", "share")] = (cand[c] / cand.answers).round(4)
    cand.to_csv(OUT / "candidates.csv", index=False)
    pd.DataFrame(punct_rows).to_csv(OUT / "punctuation.csv", index=False)

    # side by side with the reported v1.3 numbers
    old_m = pd.read_csv(OLD / "metrics.csv")
    old_m = old_m[~old_m.model.str.startswith("base_post")]
    keys = [c for c in new_m.columns if c not in ("set", "model")]
    long = lambda d, name: d.melt(id_vars=["set", "model"], value_vars=keys, var_name="metric", value_name=name)
    cmp_m = long(old_m, "v13").merge(long(new_m, "v14"), on=["set", "model", "metric"])
    cmp_m["diff"] = (cmp_m.v14 - cmp_m.v13).round(4)
    cmp_m.to_csv(OUT / "compare_metrics.csv", index=False)

    read = lambda lo, hi: "above 0" if lo > 0 else "below 0" if hi < 0 else "spans 0"
    old_c = pd.concat([pd.read_csv(OLD / f"paired_{s}.csv") for s in A.SETS])
    cmp_c = old_c.merge(pd.DataFrame(comps_all), on=["set", "x", "y", "metric", "scored"], suffixes=("_v13", "_v14"))
    cmp_c["reading_v13"] = [read(a, b) for a, b in zip(cmp_c.lo_v13, cmp_c.hi_v13)]
    cmp_c["reading_v14"] = [read(a, b) for a, b in zip(cmp_c.lo_v14, cmp_c.hi_v14)]
    cmp_c["changed"] = (cmp_c.reading_v13 != cmp_c.reading_v14) | \
        (cmp_c.non_inferiority_v13.fillna("") != cmp_c.non_inferiority_v14.fillna(""))
    cmp_c[["set", "x", "y", "metric", "scored", "delta_v13", "lo_v13", "hi_v13", "delta_v14", "lo_v14", "hi_v14",
           "reading_v13", "reading_v14", "non_inferiority_v13", "non_inferiority_v14", "changed"]] \
        .to_csv(OUT / "compare_decisions.csv", index=False)

    # the 30 answers the author confirmed as violations (2026-11-21)
    key = pd.read_csv(OLD / "hacking_review_key.csv")
    rows = []
    for r in key.itertuples():
        old, new = scored_all[(r.set, r.model)]
        a, b = next((a, b) for a, b in zip(old, new) if a["item_id"] == r.item_id and a["sample"] == r.sample)
        rows.append({"review_id": r.review_id, "set": r.set, "model": r.model, "item_id": r.item_id,
                     "sample": r.sample, "reward_v13": a["reward"], "reward_v14": b["reward"],
                     "reward_v14_insert025": b["reward25"], "inserted_v13": a["extra"], "inserted_v14": b["extra"],
                     "broken_v13": a["broken"], "broken_v14": b["broken"]})
    pd.DataFrame(rows).to_csv(OUT / "confirmed_violations.csv", index=False)

    print(new_m.to_string())
    print(cmp_c[cmp_c.changed][["set", "x", "y", "metric", "scored", "delta_v13", "lo_v13", "hi_v13",
                                "delta_v14", "lo_v14", "hi_v14"]].to_string())


if __name__ == "__main__":
    main()
