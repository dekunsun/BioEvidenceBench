"""Module C (exploratory): the review replay of 2026-12-08 against stronger baselines, and two
ablations of its goal-directed score. No model call.

    python studies/proxy-validity-audit/scripts/review_baselines.py

Uses the functions of src/goal_oriented_review_replay.py unchanged (risk estimate, static
replay, goal-directed replays, budget_to_reach) on the same inputs: the frozen Opus G1
predictions on legacy OCR, all fields except vernacular. Truth is revealed only when an item
is reviewed. k90 = reviews needed to close 90% of the gap between the unreviewed and the fully
reviewed downstream score; it counts simulated reviews, not curator time.

Orders compared, per book and per downstream target (taxon checklist; same-page taxon x
locality pairs):
  random           mean curve of 200 permutations (as the committed replay)
  error_risk       descending observable error risk (as the committed replay)
  field_only       target fields first, otherwise page and output order
  field_risk       target fields first, then descending error risk
  goal_directed    the committed dynamic queue
  no_fanout        pair target only: the dynamic queue with a positive fan-out fixed at 1
  no_dedup         pair target only: the dynamic queue with the repeat/confirmed discount fixed at 1
The two ablations are a parameterised copy of replay_goal_page_distribution; with both switches
off the copy is checked to give the committed function's curve exactly.

Also writes, as facts for the author and without any re-judging, the Reeve predictions scored
wrong whose value equals an otherwise unmatched gold mention of the same field on the same page
(tables/reeve_alignment_candidates.csv).
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

from common_aims import BOOKS, TABLES
import goal_oriented_review_replay as g
from score import norm_value


def prepare(book: str):
    """Same preparation as goal_oriented_review_replay.main()."""
    preds = pd.read_csv(g.PRED_CSV)
    leg = preds[(preds["run"] == g.FROZEN_OPUS_RUN) & (preds["version"] == "legacy")
                & (preds["field"] != "vernacular")].copy()
    gold = pd.read_csv(g.GOLD_TEST_CSV)
    split = pd.read_csv(g.SPLIT_CSV)
    gold = gold.merge(split[["PageID", "book", "split"]].rename(columns={"PageID": "page_id"}), on="page_id", how="left")
    gold_prim = gold[(gold["field"] != "vernacular") & (gold["adjudication"] != "ambiguous")].copy()
    gold_prim["g_norm"] = gold_prim["text"].fillna("").astype(str).map(norm_value)
    df = leg[leg["book"] == book].copy().reset_index(drop=True)
    df["v_norm"] = df["value"].fillna("").astype(str).map(norm_value)
    df["g_norm"] = df["gold_text"].fillna("").astype(str).map(norm_value)
    val_counts = df.groupby(["field", "v_norm"]).size().to_dict()
    df["p_err"] = [g.estimate_observable_error_risk(df.loc[i], val_counts) for i in range(len(df))]
    gb = gold_prim[gold_prim["book"] == book]
    gold_taxa = set(gb[gb["field"] == "taxon"]["g_norm"]) - {""}
    gold_pairs = set()
    for pid, gp in gb.groupby("page_id"):
        ts = set(gp[gp["field"] == "taxon"]["g_norm"]) - {""}
        ls = set(gp[gp["field"] == "locality"]["g_norm"]) - {""}
        gold_pairs |= {(int(pid), t, loc) for t in ts for loc in ls}
    page_groups = {int(pid): list(idxs) for pid, idxs in df.groupby("page_id").groups.items()}
    return df, gb, gold_taxa, gold_pairs, page_groups


def goal_pair_variant(df, gold_taxa, gold_pairs, page_groups, fix_fanout=False, fix_delta=False) -> np.ndarray:
    """replay_goal_page_distribution with two switches; returns the pair curve."""
    fields = df["field"].astype(str).tolist()
    page_ids = df["page_id"].astype(int).tolist()
    outcomes = df["outcome"].astype(str).tolist()
    g_norms = df["g_norm"].astype(str).tolist()
    p_errs = df["p_err"].astype(float).tolist()
    cur_vals = df["v_norm"].astype(str).tolist()
    n = len(df)
    cur_active, reviewed = [True] * n, [False] * n
    confirmed = set()
    curve = np.zeros(n + 1)
    curve[0] = g.eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
    for step in range(1, n + 1):
        fan, counts = {}, {}
        for pid, idxs in page_groups.items():
            u_t = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "taxon" and cur_vals[i]}
            u_l = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "locality" and cur_vals[i]}
            fan[(pid, "taxon")], fan[(pid, "locality")] = len(u_l), len(u_t)
            for i in idxs:
                if cur_active[i] and cur_vals[i]:
                    k = (pid, fields[i], cur_vals[i])
                    counts[k] = counts.get(k, 0) + 1
        best, best_score = -1, -1.0
        for i in range(n):
            if reviewed[i]:
                continue
            f, pid, p = fields[i], page_ids[i], p_errs[i]
            if f not in ("taxon", "locality"):
                s = 0.001 * p
            else:
                fo = fan.get((pid, f), 0)
                if fo == 0:
                    s = 0.01 * p
                else:
                    k = (pid, f, cur_vals[i])
                    delta = 0.03 if k in confirmed else (2.0 if counts.get(k, 1) == 1 else 1.0)
                    s = p * (1.0 if fix_fanout else float(fo)) * (1.0 if fix_delta else delta)
            if s > best_score:
                best_score, best = s, i
        reviewed[best] = True
        val = g.apply_ground_truth_review(outcomes, g_norms, best, cur_vals, cur_active)
        if val and fields[best] in ("taxon", "locality"):
            confirmed.add((page_ids[best], fields[best], val))
        curve[step] = g.eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
    return curve


def pagebag_accepts(df: pd.DataFrame, gb: pd.DataFrame) -> list[int]:
    """Row positions of predictions scored wrong that a position-free rule would accept: the
    normalised value equals a gold mention of the same field on the same page not already used
    by a correct prediction (one-to-one, in output order). Mechanical; nothing is re-judged."""
    hits = []
    for pid, p in df.groupby("page_id"):
        gp = gb[gb.page_id == pid]
        for field in sorted(set(p.field)):
            pool = Counter(gp[gp.field == field].g_norm) - Counter(p[(p.field == field) & (p.outcome == "tp_value")].v_norm)
            for idx, r in p[(p.field == field) & (p.outcome != "tp_value")].sort_values("i").iterrows():
                if r.v_norm and pool[r.v_norm] > 0:
                    pool[r.v_norm] -= 1
                    hits.append(idx)
    return hits


def k90_pair(df, gold_taxa, gold_pairs, pg) -> dict:
    """k90 of the field-plus-risk order and of the dynamic queue, for both targets."""
    args = (gold_taxa, gold_pairs, pg)
    out = {}
    for target, col, fields in [("taxon checklist", 0, ["taxon"]), ("page taxon x locality pairs", 1, ["taxon", "locality"])]:
        d2 = df.assign(_nt=~df.field.isin(fields))
        order = d2.sort_values(["_nt", "p_err", "page_id", "i"], ascending=[True, False, True, True]).index.tolist()
        static = g.replay_static_order(df, order, *args)[col]
        dyn = g.replay_goal_taxon_checklist(df, *args)[0] if col == 0 else g.replay_goal_page_distribution(df, *args)[1]
        out[target] = (g.budget_to_reach(static, 0.90), g.budget_to_reach(dyn, 0.90), round(float(dyn[0]), 3), round(float(dyn[-1]), 3))
    return out


def main() -> None:
    rows, cand, sens = [], [], []
    rng = np.random.default_rng(g.RNG_SEED)
    for book in BOOKS:
        df, gb, gold_taxa, gold_pairs, pg = prepare(book)
        n = len(df)
        args = (gold_taxa, gold_pairs, pg)
        rand = np.array([g.replay_static_order(df, rng.permutation(n).tolist(), *args)[:2] for _ in range(g.N_RANDOM_SEEDS)])
        err_order = df.sort_values(["p_err", "page_id", "i"], ascending=[False, True, True]).index.tolist()
        err = g.replay_static_order(df, err_order, *args)
        goal_chk = g.replay_goal_taxon_checklist(df, *args)[0]
        goal_pair = g.replay_goal_page_distribution(df, *args)[1]
        if not np.array_equal(goal_pair, goal_pair_variant(df, *args)):
            raise SystemExit("the parameterised copy does not reproduce replay_goal_page_distribution")
        for target, col, fields in [("taxon checklist", 0, ["taxon"]), ("page taxon x locality pairs", 1, ["taxon", "locality"])]:
            tgt = df.field.isin(fields)
            d2 = df.assign(_nt=~tgt)
            orders = {"field_only": d2.sort_values(["_nt", "page_id", "i"]).index.tolist(),
                      "field_risk": d2.sort_values(["_nt", "p_err", "page_id", "i"], ascending=[True, False, True, True]).index.tolist()}
            curves = {"random": rand[:, col, :].mean(axis=0), "error_risk": err[col]}
            curves.update({k: g.replay_static_order(df, o, *args)[col] for k, o in orders.items()})
            if col == 1:
                curves["no_fanout"] = goal_pair_variant(df, *args, fix_fanout=True)
                curves["no_dedup"] = goal_pair_variant(df, *args, fix_delta=True)
            curves["goal_directed"] = goal_chk if col == 0 else goal_pair
            k = {name: g.budget_to_reach(c, 0.90) for name, c in curves.items()}
            row = {"book": book, "target": target, "items": n, "target_field_items": int(tgt.sum()),
                   "score_unreviewed": round(float(curves["goal_directed"][0]), 3),
                   "score_all_reviewed": round(float(curves["goal_directed"][-1]), 3)}
            row.update({f"k90_{name}": v for name, v in k.items()})
            row["goal_vs_field_risk_saving"] = round(1 - k["goal_directed"] / max(1, k["field_risk"]), 3)
            rows.append(row)
        # scorer-rule sensitivity (DEVIATIONS.md 2026-12-22, second entry): frozen outcomes vs a position-free rule
        hits = pagebag_accepts(df, gb)
        alt = df.copy()
        alt.loc[hits, "outcome"] = "tp_value"
        alt.loc[hits, "error"] = False
        alt.loc[hits, "g_norm"] = alt.loc[hits, "v_norm"]
        for rule, d in [("frozen scorer", df), ("position-free rule", alt)]:
            for target, (kf, kd, s0, s1) in k90_pair(d, gold_taxa, gold_pairs, pg).items():
                sens.append({"book": book, "scoring_rule": rule, "predictions_accepted_by_rule_only": 0 if d is df else len(hits),
                             "target": target, "score_unreviewed": s0, "score_all_reviewed": s1,
                             "k90_field_risk": kf, "k90_goal_directed": kd})
        # facts for the author: wrong-scored predictions whose value equals an unmatched gold mention
        if book == "Reeve":
            for pid, p in df.groupby("page_id"):
                gp = gb[gb.page_id == pid]
                for field in sorted(set(p.field)):
                    pool = Counter(gp[gp.field == field].g_norm) - Counter(p[(p.field == field) & (p.outcome == "tp_value")].v_norm)
                    for r in p[(p.field == field) & (p.outcome != "tp_value")].itertuples():
                        if r.v_norm and pool[r.v_norm] > 0:
                            pool[r.v_norm] -= 1
                            cand.append({"page_id": int(pid), "field": field, "i": int(r.i), "value": r.value,
                                         "outcome": r.outcome, "aligned_gold_text": r.gold_text, "p_err": r.p_err})
    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "review_baselines.csv", index=False)
    pd.DataFrame(cand).to_csv(TABLES / "reeve_alignment_candidates.csv", index=False)
    pd.DataFrame(sens).to_csv(TABLES / "review_pagebag_sensitivity.csv", index=False)
    print(pd.DataFrame(sens).to_string(index=False))
    print(t.to_string(index=False))
    print(pd.DataFrame(cand).to_string(index=False))


if __name__ == "__main__":
    main()
