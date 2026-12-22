"""Module B (exploratory): what a second reading adds, by where the second reading comes from.
No model call.

    python studies/proxy-validity-audit/scripts/cross_representation.py

Primary extraction: the frozen Opus G1 test predictions with the frozen scorer's outcome per
prediction (results/analysis_test_main/rq4_flags.csv), primary fields, on legacy OCR and on
modern OCR. A prediction is "accepted" by a strategy and "referred" otherwise; the outcome is
used only afterwards, to count errors (error = outcome is not a value-level true positive).

Strategies
  direct          accept everything (no check)
  rq4_flag        the pre-registered flag (overlapping span from the second model + gates)
  second_same     the second model (Gemini G1) reading the SAME text gives the same value
  lookup_modern   no second model: the value occurs in the modern OCR text of the page
  second_modern   the second model reading the modern OCR gives the same value
  second_image    the second model reading the page image (V1) gives the same value
All but `direct` also require the gates of the pre-registered flag: evidence located cleanly
(analysis.CLEAN) and analysis.type_check passed. "Same value" = equal score.norm_value, matched
one-to-one within page and field in the primary model's output order.

Books are never pooled. Intervals: 5,000 resamples of the test pages within a book, paired.
Writes tables/cross_representation.csv and cross_representation_differences.csv.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

from common_aims import BOOKS, ROOT, SEED, TABLES
import analysis
import score

RES = ROOT / "results"
SECOND_TEXT = RES / "20261119-2052_gemini-4-carbon_test_sync" / "test_mentions.csv"
SECOND_IMAGE = RES / "20261120-0729_explore_V1_gemini-4-carbon" / "test_mentions.csv"
N_BOOT = 5000


def value_match(prim: pd.DataFrame, second: pd.DataFrame) -> np.ndarray:
    """One-to-one match of normalised values within (page, field), in the primary's order."""
    pool: dict = {}
    for (pid, field), g in second.groupby(["page_id", "field"]):
        pool[(pid, field)] = Counter(v for v in (score.norm_value(str(x)) for x in g.value.fillna("")) if v)
    out = []
    for r in prim.itertuples():
        v = score.norm_value(str(r.value) if pd.notna(r.value) else "")
        c = pool.get((r.page_id, r.field))
        hit = bool(v) and c is not None and c[v] > 0
        if hit:
            c[v] -= 1
        out.append(hit)
    return np.array(out)


def lookup(prim: pd.DataFrame, version: str) -> np.ndarray:
    text = {p: score.norm_value(score.page_text(version, int(p))) for p in prim.page_id.unique()}
    out = []
    for r in prim.itertuples():
        v = score.norm_value(str(r.value) if pd.notna(r.value) else "")
        out.append(bool(v) and v in text[r.page_id])
    return np.array(out)


def matched_budget(t: pd.DataFrame) -> None:
    """Expected errors found with k reviews (DEVIATIONS.md, second entry of 2026-12-22).

    A strategy reviews the records it refers first, then the records it accepts, in random order
    within each group, so the expectation is exact: k/r of the referred errors while k <= r, then
    all referred errors plus (k - r)/accepted of the accepted-set errors. Random routing finds
    k times the overall error rate. The error-risk order is the observable risk score of the
    review replay (src/goal_oriented_review_replay.py), replayed in descending order.
    """
    import goal_oriented_review_replay as g
    out = []
    leg = t[t.primary_text == "legacy"]
    for book in BOOKS:
        b = leg[leg.book == book].set_index("strategy")
        n, errors = int(b.loc["direct", "candidates"]), int(b.loc["direct", "errors_accepted"])
        preds = pd.read_csv(g.PRED_CSV)
        df = preds[(preds.run == g.FROZEN_OPUS_RUN) & (preds.version == "legacy") & (preds.field != "vernacular")
                   & (preds.book == book)].copy().reset_index(drop=True)
        if len(df) != n:
            raise SystemExit("the review replay and module B do not cover the same records")
        df["v_norm"] = df.value.fillna("").astype(str).map(score.norm_value)
        counts = df.groupby(["field", "v_norm"]).size().to_dict()
        df["p_err"] = [g.estimate_observable_error_risk(df.loc[i], counts) for i in range(len(df))]
        order = df.sort_values(["p_err", "page_id", "i"], ascending=[False, True, True])
        risk_found = np.concatenate([[0], np.cumsum(order.error.astype(bool).to_numpy())])
        budgets = sorted({30} | {int(b.loc[s, "referred"]) for s in b.index if s not in ("direct", "rq4_flag")})
        for k in budgets:
            row = {"book": book, "records": n, "errors": errors, "budget": k,
                   "random_routing": round(k * errors / n, 1), "error_risk_order": int(risk_found[k])}
            for s in ["second_same", "lookup_modern", "second_modern", "second_image"]:
                r, er = int(b.loc[s, "referred"]), int(b.loc[s, "errors_referred"])
                acc, ea = int(b.loc[s, "accepted"]), int(b.loc[s, "errors_accepted"])
                row[s] = round(k * er / r, 1) if k <= r else round(er + (k - r) * ea / acc, 1)
            out.append(row)
    m = pd.DataFrame(out)
    m.to_csv(TABLES / "matched_review_budget.csv", index=False)
    print(m.to_string(index=False))


def main() -> None:
    flags = pd.read_csv(RES / "analysis_test_main" / "rq4_flags.csv")
    flags = flags[(flags.condition == "G1") & flags.field.isin(score.PRIMARY_FIELDS)]
    sec = pd.read_csv(SECOND_TEXT)
    sec = sec[(sec.condition == "G1") & sec.field.isin(score.PRIMARY_FIELDS)]
    img = pd.read_csv(SECOND_IMAGE)
    img = img[img.field.isin(score.PRIMARY_FIELDS)]

    rows, diffs = [], []
    rng = np.random.default_rng(SEED)
    for version in ["legacy", "modern_dots-mocr"]:
        prim = flags[flags.version == version].sort_values(["page_id", "i"]).reset_index(drop=True)
        gate = np.array([s in analysis.CLEAN and analysis.type_check(f, "" if pd.isna(v) else str(v))[0]
                         for s, f, v in zip(prim.status, prim.field, prim.value)])
        if not (gate == (prim.clean & prim.type_ok).to_numpy()).all():
            raise SystemExit("gates differ from the committed rq4_flags.csv")
        strat = {"direct": np.ones(len(prim), bool), "rq4_flag": prim.flagged.to_numpy(bool),
                 "second_same": gate & value_match(prim, sec[sec.version == version])}
        if version == "legacy":
            strat["lookup_modern"] = gate & lookup(prim, "modern_dots-mocr")
            strat["second_modern"] = gate & value_match(prim, sec[sec.version == "modern_dots-mocr"])
        strat["second_image"] = gate & value_match(prim, img)
        err = (prim.outcome != "tp_value").to_numpy()
        loc_wrong = ~prim.lenient.astype(bool).to_numpy()
        for book in BOOKS:
            b = (prim.book == book).to_numpy()
            for name, acc in strat.items():
                a, r = b & acc, b & ~acc
                rows.append({"primary_text": version, "book": book, "strategy": name, "candidates": int(b.sum()),
                             "accepted": int(a.sum()), "errors_accepted": int((a & err).sum()),
                             "error_rate_accepted": round(float((a & err).sum() / max(a.sum(), 1)), 4),
                             "referred": int(r.sum()), "errors_referred": int((r & err).sum()),
                             "referred_wrong_place": int((r & loc_wrong).sum())})
            # paired page bootstrap of differences in the accepted-set error rate
            pages = sorted(prim.page_id[b].unique())
            pid = prim.page_id.to_numpy()
            per = {name: np.array([[(acc & err & (pid == p)).sum(), (acc & (pid == p)).sum()] for p in pages], float)
                   for name, acc in strat.items()}
            pairs = ([("second_same", "second_modern"), ("second_same", "lookup_modern"), ("second_same", "second_image"),
                      ("lookup_modern", "second_modern")] if version == "legacy"
                     else [("direct", "second_same"), ("direct", "second_image")])
            draws = rng.integers(0, len(pages), (N_BOOT, len(pages)))
            rate = lambda m, idx: m[idx, 0].sum() / max(m[idx, 1].sum(), 1)
            for x, y in pairs:
                pt = rate(per[y], np.arange(len(pages))) - rate(per[x], np.arange(len(pages)))
                bs = np.array([rate(per[y], d) - rate(per[x], d) for d in draws])
                lo, hi = np.percentile(bs, [2.5, 97.5])
                diffs.append({"primary_text": version, "book": book, "from": x, "to": y,
                              "diff_error_rate_pp": round(100 * pt, 2), "ci_lo_pp": round(100 * lo, 2),
                              "ci_hi_pp": round(100 * hi, 2), "errors_from": int(per[x][:, 0].sum()),
                              "errors_to": int(per[y][:, 0].sum())})
    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "cross_representation.csv", index=False)
    matched_budget(t)
    d = pd.DataFrame(diffs)
    d.to_csv(TABLES / "cross_representation_differences.csv", index=False)
    print(t.to_string(index=False))
    print(d.to_string(index=False))


if __name__ == "__main__":
    main()
