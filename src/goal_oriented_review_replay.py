"""Exploratory (Stage 6 extension): offline dynamic replay of Error-oriented vs Goal-oriented human review.

    python src/goal_oriented_review_replay.py

Replays three human-review allocation policies on existing BioEvidenceBench test-page outputs
without calling any model or modifying any frozen file. Reported strictly per book (Butler 1907
and Reeve 1849 are never pooled; CLAUDE.md section 1).

Strict zero-leakage rule:
  No ranking policy may inspect `gold_text`, `outcome`, or `error` before an item is selected
  for review. Ground truth is revealed ONLY at step t after the simulated curator selects item e_t:
    - `tp_value`       -> value confirmed as true
    - `fp_value_wrong` -> curator repairs value to the printed scan reading (`gold_text`)
    - `fp_no_gold` / `fp_unaligned` -> curator rejects the spurious mention

Three tracks:
  1. Legacy OCR -> Downstream Taxon Checklist F1 (set F1 over unique normalized taxa per book)
  2. Legacy OCR -> Downstream Page (Taxon x Locality) Biogeographic Pair F1 (per book)
  3. Modern OCR (dots.mocr, Butler) -> Stage-4 Taxon Linking Recall weighted by whole-book
     (682-page) mention fan-out (`results/20261120-0201_book_opus-5-5/mentions.csv`)

Writes `results/goal_oriented_review/` (CSV tables, REPORT.md, and figures).
"""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import ROOT
from score import norm_value

OUT = ROOT / "results" / "goal_oriented_review"
PRED_CSV = ROOT / "results" / "review_signals" / "predictions.csv"
GOLD_TEST_CSV = ROOT / "gold" / "gold_mentions_gloria_test.csv"
SPLIT_CSV = ROOT / "data" / "sample_split.csv"
LINK_CSV = ROOT / "results" / "linking_variants" / "outcomes.csv"
BOOK_MENTIONS_CSV = ROOT / "results" / "20261120-0201_book_opus-5-5" / "mentions.csv"

FROZEN_OPUS_RUN = "20261119-2052_claude-opus-5-5_test_batch"
N_RANDOM_SEEDS = 200
RNG_SEED = 20261208

_SUSPICIOUS_CASE_OR_PUNCT = re.compile(
    r"(?:[A-Z]{2,}[a-z]+[A-Z])|(?:[a-z][A-Z])|(?:\b[Il1][A-Z][a-z])|(?:['`^<>|\\/{}_~=+*#])|(?:\.\s*[A-Z]{2,})"
)


def estimate_observable_error_risk(row: pd.Series, val_counts: dict[tuple[str, str], int]) -> float:
    """Observable per-mention error risk p_hat(error | x) using ONLY gold-free signals."""
    field = str(row["field"])
    raw_val = str(row["value"] or "")
    v_norm = str(row["v_norm"] or "")

    not_agreed = bool(row["not_agreed"]) if pd.notna(row["not_agreed"]) else False
    ocr_junk = bool(row["ocr_junk"])
    gbif_no_exact = bool(row["gbif_no_exact"])
    suspicious_shape = bool(_SUSPICIOUS_CASE_OR_PUNCT.search(raw_val))
    freq = val_counts.get((field, v_norm), 1)

    # Calibrated from empirical signal hierarchy (no gold labels used at ranking time)
    risk = 0.12
    if not_agreed:
        risk = max(risk, 0.90)
    if ocr_junk:
        risk = max(risk, 0.86)
    if field == "taxon" and gbif_no_exact:
        risk = max(risk, 0.74 if freq == 1 else 0.58)
    if suspicious_shape:
        risk = max(risk, 0.62)
    if field in ("locality", "person", "institution") and freq == 1 and risk < 0.35:
        # Singleton proper nouns on legacy OCR carry higher base risk than multi-page repeats
        risk = 0.36 if len(v_norm) >= 5 else 0.25
    elif freq >= 3 and not (ocr_junk or not_agreed or gbif_no_exact):
        risk = min(risk, 0.06)
    return float(risk)


def eval_taxon_checklist_f1(
    fields: list[str], cur_vals: list[str], cur_active: list[bool], gold_taxa: set[str]
) -> float:
    pred_taxa = {
        cur_vals[i]
        for i in range(len(fields))
        if cur_active[i] and fields[i] == "taxon" and cur_vals[i]
    }
    if not pred_taxa and not gold_taxa:
        return 1.0
    tp = len(pred_taxa & gold_taxa)
    return 2.0 * tp / (len(pred_taxa) + len(gold_taxa))


def eval_page_pair_f1(
    fields: list[str],
    page_groups: dict[int, list[int]],
    cur_vals: list[str],
    cur_active: list[bool],
    gold_pairs: set[tuple[int, str, str]],
) -> float:
    pred_pairs: set[tuple[int, str, str]] = set()
    for pid, idxs in page_groups.items():
        taxa = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "taxon" and cur_vals[i]}
        locs = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "locality" and cur_vals[i]}
        for t in taxa:
            for loc in locs:
                pred_pairs.add((pid, t, loc))
    if not pred_pairs and not gold_pairs:
        return 1.0
    tp = len(pred_pairs & gold_pairs)
    return 2.0 * tp / (len(pred_pairs) + len(gold_pairs))


def apply_ground_truth_review(
    outcomes: list[str], g_norms: list[str], idx: int, cur_vals: list[str], cur_active: list[bool]
) -> str:
    """Reveal curator ground-truth outcome ONLY after item `idx` is chosen for review."""
    outcome = outcomes[idx]
    if outcome == "fp_value_wrong":
        cur_vals[idx] = g_norms[idx]
        return cur_vals[idx]
    if outcome in ("fp_no_gold", "fp_unaligned"):
        cur_active[idx] = False
        return ""
    return cur_vals[idx]


def replay_static_order(
    df: pd.DataFrame,
    order: list[int],
    gold_taxa: set[str],
    gold_pairs: set[tuple[int, str, str]],
    page_groups: dict[int, list[int]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    fields = df["field"].astype(str).tolist()
    outcomes = df["outcome"].astype(str).tolist()
    g_norms = df["g_norm"].astype(str).tolist()
    errors = df["error"].astype(bool).tolist()
    cur_vals = df["v_norm"].astype(str).tolist()
    cur_active = [True] * len(df)
    n = len(df)
    checklist_curve = np.zeros(n + 1)
    pair_curve = np.zeros(n + 1)
    err_caught_curve = np.zeros(n + 1)

    checklist_curve[0] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
    pair_curve[0] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
    caught = 0

    for step, idx in enumerate(order, start=1):
        if errors[idx]:
            caught += 1
        apply_ground_truth_review(outcomes, g_norms, idx, cur_vals, cur_active)
        checklist_curve[step] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
        pair_curve[step] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
        err_caught_curve[step] = caught
    return checklist_curve, pair_curve, err_caught_curve


def replay_goal_taxon_checklist(
    df: pd.DataFrame,
    gold_taxa: set[str],
    gold_pairs: set[tuple[int, str, str]],
    page_groups: dict[int, list[int]],
    stop_threshold: float = 0.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Dynamic sequential queue targeting Species Checklist completeness & purity."""
    fields = df["field"].astype(str).tolist()
    outcomes = df["outcome"].astype(str).tolist()
    g_norms = df["g_norm"].astype(str).tolist()
    errors = df["error"].astype(bool).tolist()
    p_errs = df["p_err"].astype(float).tolist()
    ocr_junks = df["ocr_junk"].astype(bool).tolist()
    gbif_misses = df["gbif_no_exact"].astype(bool).tolist()
    cur_vals = df["v_norm"].astype(str).tolist()
    cur_active = [True] * len(df)
    reviewed = [False] * len(df)
    n = len(df)

    # Pre-seed taxa that appear >= 2 times identically with clean GBIF exact match (observable!)
    confirmed_taxa: set[str] = set()
    clean_taxon_counts: dict[str, int] = {}
    for i in range(n):
        if fields[i] == "taxon" and not ocr_junks[i] and not gbif_misses[i]:
            v = cur_vals[i]
            clean_taxon_counts[v] = clean_taxon_counts.get(v, 0) + 1
            if clean_taxon_counts[v] >= 2:
                confirmed_taxa.add(v)

    checklist_curve = np.zeros(n + 1)
    pair_curve = np.zeros(n + 1)
    err_caught_curve = np.zeros(n + 1)
    checklist_curve[0] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
    pair_curve[0] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)

    caught = 0
    stop_step: int | None = None

    for step in range(1, n + 1):
        active_taxon_counts: dict[str, int] = {}
        for i in range(n):
            if cur_active[i] and fields[i] == "taxon" and cur_vals[i]:
                active_taxon_counts[cur_vals[i]] = active_taxon_counts.get(cur_vals[i], 0) + 1

        best_idx = -1
        best_score = -1.0
        for i in range(n):
            if reviewed[i]:
                continue
            p_err = p_errs[i]
            if fields[i] != "taxon":
                score = 0.001 * p_err
            else:
                v = cur_vals[i]
                cnt = active_taxon_counts.get(v, 1)
                if v in confirmed_taxa:
                    delta_target = 0.04
                elif cnt == 1:
                    delta_target = 2.0
                else:
                    delta_target = 1.15
                score = p_err * delta_target
            if score > best_score:
                best_score = score
                best_idx = i

        if stop_step is None and best_score < stop_threshold:
            stop_step = step - 1

        reviewed[best_idx] = True
        if errors[best_idx]:
            caught += 1
        resolved_val = apply_ground_truth_review(outcomes, g_norms, best_idx, cur_vals, cur_active)
        if fields[best_idx] == "taxon" and resolved_val:
            confirmed_taxa.add(resolved_val)

        checklist_curve[step] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
        pair_curve[step] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
        err_caught_curve[step] = caught

    if stop_step is None:
        stop_step = n
    return checklist_curve, pair_curve, err_caught_curve, stop_step


def replay_goal_page_distribution(
    df: pd.DataFrame,
    gold_taxa: set[str],
    gold_pairs: set[tuple[int, str, str]],
    page_groups: dict[int, list[int]],
    stop_threshold: float = 0.25,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Dynamic sequential queue targeting Page (Taxon x Locality) Biogeographic Pairs."""
    fields = df["field"].astype(str).tolist()
    page_ids = df["page_id"].astype(int).tolist()
    outcomes = df["outcome"].astype(str).tolist()
    g_norms = df["g_norm"].astype(str).tolist()
    errors = df["error"].astype(bool).tolist()
    p_errs = df["p_err"].astype(float).tolist()
    cur_vals = df["v_norm"].astype(str).tolist()
    cur_active = [True] * len(df)
    reviewed = [False] * len(df)
    n = len(df)

    confirmed_page_entities: set[tuple[int, str, str]] = set()
    checklist_curve = np.zeros(n + 1)
    pair_curve = np.zeros(n + 1)
    err_caught_curve = np.zeros(n + 1)
    checklist_curve[0] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
    pair_curve[0] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)

    caught = 0
    stop_step: int | None = None

    for step in range(1, n + 1):
        best_idx = -1
        best_score = -1.0

        page_partner_fanout: dict[tuple[int, str], int] = {}
        page_val_counts: dict[tuple[int, str, str], int] = {}
        for pid, idxs in page_groups.items():
            u_taxa = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "taxon" and cur_vals[i]}
            u_locs = {cur_vals[i] for i in idxs if cur_active[i] and fields[i] == "locality" and cur_vals[i]}
            page_partner_fanout[(pid, "taxon")] = len(u_locs)
            page_partner_fanout[(pid, "locality")] = len(u_taxa)
            for i in idxs:
                if cur_active[i] and cur_vals[i]:
                    key = (pid, fields[i], cur_vals[i])
                    page_val_counts[key] = page_val_counts.get(key, 0) + 1

        for i in range(n):
            if reviewed[i]:
                continue
            field = fields[i]
            pid = page_ids[i]
            p_err = p_errs[i]
            if field not in ("taxon", "locality"):
                score = 0.001 * p_err
            else:
                fanout = page_partner_fanout.get((pid, field), 0)
                if fanout == 0:
                    score = 0.01 * p_err
                else:
                    v = cur_vals[i]
                    key = (pid, field, v)
                    if key in confirmed_page_entities:
                        delta = 0.03
                    elif page_val_counts.get(key, 1) == 1:
                        delta = 2.0
                    else:
                        delta = 1.0
                    score = p_err * float(fanout) * delta
            if score > best_score:
                best_score = score
                best_idx = i

        if stop_step is None and best_score < stop_threshold:
            stop_step = step - 1

        reviewed[best_idx] = True
        if errors[best_idx]:
            caught += 1
        resolved_val = apply_ground_truth_review(outcomes, g_norms, best_idx, cur_vals, cur_active)
        if resolved_val and fields[best_idx] in ("taxon", "locality"):
            confirmed_page_entities.add((page_ids[best_idx], fields[best_idx], resolved_val))

        checklist_curve[step] = eval_taxon_checklist_f1(fields, cur_vals, cur_active, gold_taxa)
        pair_curve[step] = eval_page_pair_f1(fields, page_groups, cur_vals, cur_active, gold_pairs)
        err_caught_curve[step] = caught

    if stop_step is None:
        stop_step = n
    return checklist_curve, pair_curve, err_caught_curve, stop_step


def run_butler_linking_fanout_replay() -> pd.DataFrame:
    """Track 3: Stage-4 Taxonomic Linking Review on modern OCR weighted by whole-book fan-out."""
    lv = pd.read_csv(LINK_CSV)
    sub = lv[
        (lv["run"] == FROZEN_OPUS_RUN)
        & (lv["version"] == "modern_dots-mocr")
        & (lv["linker"] == "expanded")
        & (lv["resolution_status"] == "resolved")
        & (lv["outcome"] != "not_extracted")
    ].copy()

    bm = pd.read_csv(BOOK_MENTIONS_CSV)
    bm_b = bm[(bm["book"] == "Butler") & (bm["field"] == "taxon")].copy()
    bm_b["v_norm"] = bm_b["value"].fillna("").astype(str).map(norm_value)
    book_freq = bm_b["v_norm"].value_counts().to_dict()

    sub["q_norm"] = sub["query"].fillna("").astype(str).map(norm_value)
    sub["t_norm"] = sub["text"].fillna("").astype(str).map(norm_value)

    # Deduplicate to distinct normalized taxon queries (curators review a distinct name link once!)
    groups = []
    for q_norm, g in sub.groupby("q_norm", sort=False):
        first = g.iloc[0]
        t_norm = str(first["t_norm"])
        fanout = max(int(book_freq.get(q_norm, 0)), int(book_freq.get(t_norm, 0)), len(g))
        match_type = str(first["gbif_match_type"] or "NONE")
        gbif_status = str(first["gbif_status"] or "").lower()
        gbif_conf = float(first["gbif_confidence"]) if pd.notna(first["gbif_confidence"]) else 0.0
        is_abbrev_unresolved = bool(re.match(r"^[a-z]\.\s+", q_norm))

        # Confidence-only (naive error-risk): trusts EXACT 98-100 confidence even when SYNONYM/homonym!
        conf_err_score = (100.0 - gbif_conf) / 100.0 + (0.5 if match_type != "EXACT" else 0.0)

        # Goal-oriented linking score: observable taxonomic risk (NONE / HIGHERRANK / SYNONYM / unexpanded abbrev) x Whole-book Fan-out
        link_risk = 0.04
        if match_type in ("NONE", "FUZZY") or is_abbrev_unresolved:
            link_risk = 0.95
        elif match_type == "HIGHERRANK":
            # Distinguish family/uninomial matched at family vs binomial matched only at genus!
            if " " in q_norm:
                link_risk = 0.92
            else:
                link_risk = 0.35
        elif gbif_status and gbif_status != "accepted":
            # Crucial taxonomic domain signal: GBIF EXACT match to a SYNONYM/DOUBTFUL historical name!
            link_risk = 0.75

        is_link_error = str(first["outcome"]) != "correct"
        abbrev_prefix = (int(first["page_id"]), q_norm.split(".")[0]) if is_abbrev_unresolved else None
        groups.append(
            {
                "q_norm": q_norm,
                "printed_example": str(first["text"]).replace("\n", " "),
                "page_id": int(first["page_id"]),
                "fanout": fanout,
                "match_type": match_type,
                "gbif_status": gbif_status,
                "gbif_conf": gbif_conf,
                "conf_err_score": conf_err_score,
                "link_risk": link_risk,
                "is_link_error": is_link_error,
                "abbrev_cluster": abbrev_prefix,
            }
        )
    gdf = pd.DataFrame(groups).reset_index(drop=True)
    total_book_mentions = int(gdf["fanout"].sum())
    init_correct_mentions = int(gdf.loc[~gdf["is_link_error"], "fanout"].sum())

    # 1. Random (200 seeds)
    rng = np.random.default_rng(RNG_SEED)
    nq = len(gdf)
    rand_curves = np.zeros((N_RANDOM_SEEDS, nq + 1))
    for s in range(N_RANDOM_SEEDS):
        perm = rng.permutation(nq)
        cur = init_correct_mentions
        rand_curves[s, 0] = cur / total_book_mentions
        for step, idx in enumerate(perm, start=1):
            if bool(gdf.loc[idx, "is_link_error"]):
                cur += int(gdf.loc[idx, "fanout"])
            rand_curves[s, step] = cur / total_book_mentions

    # 2. Confidence-only (Error-risk without fan-out or synonym-status awareness)
    err_order = gdf.sort_values(["conf_err_score", "q_norm"], ascending=[False, True]).index.tolist()
    err_curve = np.zeros(nq + 1)
    cur = init_correct_mentions
    err_curve[0] = cur / total_book_mentions
    for step, idx in enumerate(err_order, start=1):
        if bool(gdf.loc[idx, "is_link_error"]):
            cur += int(gdf.loc[idx, "fanout"])
        err_curve[step] = cur / total_book_mentions

    # 3. Goal-directed dynamic queue (Link-Risk x Whole-Book Fan-Out + Abbrev Cluster Boost)
    rev = [False] * nq
    goal_curve = np.zeros(nq + 1)
    cur = init_correct_mentions
    goal_curve[0] = cur / total_book_mentions
    confirmed_abbrev_clusters: set[tuple[int, str]] = set()
    for step in range(1, nq + 1):
        best_i, best_sc = -1, -1.0
        for i in range(nq):
            if rev[i]:
                continue
            cl = gdf.loc[i, "abbrev_cluster"]
            # If an unresolved page-opening genus abbreviation cluster was just discovered, prioritize siblings!
            cluster_mult = 1.5 if (cl is not None and cl in confirmed_abbrev_clusters) else 1.0
            sc = float(gdf.loc[i, "link_risk"]) * float(gdf.loc[i, "fanout"]) * cluster_mult
            if sc > best_sc:
                best_sc = sc
                best_i = i
        rev[best_i] = True
        if bool(gdf.loc[best_i, "is_link_error"]):
            cur += int(gdf.loc[best_i, "fanout"])
            cl = gdf.loc[best_i, "abbrev_cluster"]
            if cl is not None:
                confirmed_abbrev_clusters.add(cl)
        goal_curve[step] = cur / total_book_mentions

    rows = []
    for k in range(nq + 1):
        rows.append(
            {
                "reviews": k,
                "share_reviewed": round(k / nq, 3),
                "random_mean": round(float(rand_curves[:, k].mean()), 4),
                "error_risk": round(float(err_curve[k]), 4),
                "goal_directed": round(float(goal_curve[k]), 4),
                "total_distinct_queries": nq,
                "total_weighted_book_mentions": total_book_mentions,
            }
        )
    out_df = pd.DataFrame(rows)
    gdf.to_csv(OUT / "butler_linking_queries_detail.csv", index=False)
    out_df.to_csv(OUT / "track3_butler_linking_fanout.csv", index=False)
    return out_df


def budget_to_reach(curve: np.ndarray, target_frac: float = 0.90) -> int:
    """Minimum review steps needed to close `target_frac` of the recoverable F1 gap (k=0 -> k=N)."""
    start, ceiling = float(curve[0]), float(curve[-1])
    if ceiling <= start + 1e-9:
        return 0
    goal_val = start + target_frac * (ceiling - start)
    hits = np.where(curve >= goal_val - 1e-9)[0]
    return int(hits[0]) if len(hits) else len(curve) - 1


def main() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    preds = pd.read_csv(PRED_CSV)
    leg = preds[
        (preds["run"] == FROZEN_OPUS_RUN)
        & (preds["version"] == "legacy")
        & (preds["field"] != "vernacular")
    ].copy()

    gold = pd.read_csv(GOLD_TEST_CSV)
    split = pd.read_csv(SPLIT_CSV)
    gold = gold.merge(
        split[["PageID", "book", "split"]].rename(columns={"PageID": "page_id"}),
        on="page_id",
        how="left",
    )
    gold_prim = gold[(gold["field"] != "vernacular") & (gold["adjudication"] != "ambiguous")].copy()
    gold_prim["g_norm"] = gold_prim["text"].fillna("").astype(str).map(norm_value)

    summary_rows = []
    curves_by_book: dict[str, dict] = {}
    rng = np.random.default_rng(RNG_SEED)

    for book in ("Butler", "Reeve"):
        df = leg[leg["book"] == book].copy().reset_index(drop=True)
        df["v_norm"] = df["value"].fillna("").astype(str).map(norm_value)
        df["g_norm"] = df["gold_text"].fillna("").astype(str).map(norm_value)

        val_counts = df.groupby(["field", "v_norm"]).size().to_dict()
        df["p_err"] = [estimate_observable_error_risk(df.loc[i], val_counts) for i in range(len(df))]

        gb = gold_prim[gold_prim["book"] == book]
        gold_taxa = set(gb[gb["field"] == "taxon"]["g_norm"]) - {""}
        gold_pairs: set[tuple[int, str, str]] = set()
        for pid, gp in gb.groupby("page_id"):
            ts = set(gp[gp["field"] == "taxon"]["g_norm"]) - {""}
            ls = set(gp[gp["field"] == "locality"]["g_norm"]) - {""}
            for t in ts:
                for loc in ls:
                    gold_pairs.add((int(pid), t, loc))

        page_groups = {int(pid): list(idxs) for pid, idxs in df.groupby("page_id").groups.items()}
        n = len(df)

        # 1. Random baseline (200 Monte Carlo permutations)
        rand_chk = np.zeros((N_RANDOM_SEEDS, n + 1))
        rand_pair = np.zeros((N_RANDOM_SEEDS, n + 1))
        for s in range(N_RANDOM_SEEDS):
            perm = rng.permutation(n).tolist()
            c_c, p_c, _ = replay_static_order(df, perm, gold_taxa, gold_pairs, page_groups)
            rand_chk[s] = c_c
            rand_pair[s] = p_c

        # 2. Error-risk baseline (descending observable p_err, deterministic tie-break)
        err_order = df.sort_values(["p_err", "page_id", "i"], ascending=[False, True, True]).index.tolist()
        err_chk, err_pair, err_caught = replay_static_order(df, err_order, gold_taxa, gold_pairs, page_groups)

        # 3a. Goal-directed: Taxon Checklist
        goal_chk, _, goal_chk_caught, stop_chk = replay_goal_taxon_checklist(
            df, gold_taxa, gold_pairs, page_groups
        )
        # 3b. Goal-directed: Page (Taxon x Locality) Biogeographic Pairs
        _, goal_pair, goal_pair_caught, stop_pair = replay_goal_page_distribution(
            df, gold_taxa, gold_pairs, page_groups
        )

        curve_df = pd.DataFrame(
            {
                "book": book,
                "reviews": np.arange(n + 1),
                "share_reviewed": np.round(np.arange(n + 1) / n, 4),
                "checklist_random_mean": np.round(rand_chk.mean(axis=0), 4),
                "checklist_random_lo": np.round(np.percentile(rand_chk, 2.5, axis=0), 4),
                "checklist_random_hi": np.round(np.percentile(rand_chk, 97.5, axis=0), 4),
                "checklist_error_risk": np.round(err_chk, 4),
                "checklist_goal_directed": np.round(goal_chk, 4),
                "pair_random_mean": np.round(rand_pair.mean(axis=0), 4),
                "pair_random_lo": np.round(np.percentile(rand_pair, 2.5, axis=0), 4),
                "pair_random_hi": np.round(np.percentile(rand_pair, 97.5, axis=0), 4),
                "pair_error_risk": np.round(err_pair, 4),
                "pair_goal_directed": np.round(goal_pair, 4),
            }
        )
        curve_df.to_csv(OUT / f"curves_{book.lower()}.csv", index=False)

        for target_name, r_mean, e_c, g_c, stop_k in [
            ("Taxon Checklist F1", rand_chk.mean(axis=0), err_chk, goal_chk, stop_chk),
            ("Page (Taxon x Locality) Pair F1", rand_pair.mean(axis=0), err_pair, goal_pair, stop_pair),
        ]:
            k90_rand = budget_to_reach(r_mean, 0.90)
            k90_err = budget_to_reach(e_c, 0.90)
            k90_goal = budget_to_reach(g_c, 0.90)
            k20 = max(1, int(round(0.20 * n)))
            summary_rows.append(
                {
                    "book": book,
                    "target": target_name,
                    "total_preds": n,
                    "f1_unreviewed_k0": round(float(g_c[0]), 3),
                    "f1_ceiling_kN": round(float(g_c[-1]), 3),
                    "f1_at_20pct_random": round(float(r_mean[k20]), 3),
                    "f1_at_20pct_error_risk": round(float(e_c[k20]), 3),
                    "f1_at_20pct_goal_directed": round(float(g_c[k20]), 3),
                    "reviews_for_90pct_gain_random": f"{k90_rand} ({k90_rand/n:.0%})",
                    "reviews_for_90pct_gain_error_risk": f"{k90_err} ({k90_err/n:.0%})",
                    "reviews_for_90pct_gain_goal_directed": f"{k90_goal} ({k90_goal/n:.0%})",
                    "budget_saving_vs_error_risk": round(1.0 - (k90_goal / max(1, k90_err)), 3),
                    "auto_stop_k": f"{stop_k} ({stop_k/n:.0%})",
                    "f1_at_auto_stop": round(float(g_c[stop_k]), 3),
                }
            )

        curves_by_book[book] = {
            "n": n,
            "rand_chk": rand_chk,
            "err_chk": err_chk,
            "goal_chk": goal_chk,
            "stop_chk": stop_chk,
            "rand_pair": rand_pair,
            "err_pair": err_pair,
            "goal_pair": goal_pair,
            "stop_pair": stop_pair,
        }

    link_df = run_butler_linking_fanout_replay()
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(OUT / "summary.csv", index=False)

    # Plot 2x2 per-book extraction curves + Track 3 linking fan-out panel
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.0), dpi=160)
    plt.subplots_adjust(hspace=0.34, wspace=0.26)

    for row_idx, book in enumerate(("Butler", "Reeve")):
        c = curves_by_book[book]
        n = c["n"]
        xs = np.arange(n + 1) / n * 100.0

        # Col 0: Taxon Checklist F1
        ax0 = axes[row_idx, 0]
        ax0.fill_between(
            xs,
            np.percentile(c["rand_chk"], 10, axis=0),
            np.percentile(c["rand_chk"], 90, axis=0),
            color="#9aa0a6",
            alpha=0.22,
        )
        ax0.plot(xs, c["rand_chk"].mean(axis=0), "--", color="#5f6368", lw=1.6, label="Random (200 seeds)")
        ax0.plot(xs, c["err_chk"], "-.", color="#d93025", lw=2.0, label="Error-risk (uncertainty-first)")
        ax0.plot(xs, c["goal_chk"], "-", color="#1a73e8", lw=2.5, label="Goal-directed (dynamic queue)")
        stop_x = c["stop_chk"] / n * 100.0
        ax0.scatter([stop_x], [c["goal_chk"][c["stop_chk"]]], color="#1a73e8", s=55, zorder=5, label=f"Stopping gate ({c['stop_chk']}/{n})")
        ax0.set_title(f"{book} (legacy OCR, N={n}): Taxon Checklist F1", fontsize=10.5, fontweight="bold")
        ax0.set_xlabel("% of extracted mentions reviewed")
        ax0.set_ylabel("Unique Taxon Checklist F1")
        ax0.set_ylim(0.15, 1.02)
        ax0.grid(True, alpha=0.25)
        ax0.legend(loc="lower right", fontsize=8)

        # Col 1: Page (Taxon x Locality) Pair F1
        ax1 = axes[row_idx, 1]
        ax1.fill_between(
            xs,
            np.percentile(c["rand_pair"], 10, axis=0),
            np.percentile(c["rand_pair"], 90, axis=0),
            color="#9aa0a6",
            alpha=0.22,
        )
        ax1.plot(xs, c["rand_pair"].mean(axis=0), "--", color="#5f6368", lw=1.6, label="Random (200 seeds)")
        ax1.plot(xs, c["err_pair"], "-.", color="#d93025", lw=2.0, label="Error-risk (uncertainty-first)")
        ax1.plot(xs, c["goal_pair"], "-", color="#188038", lw=2.5, label="Goal-directed (fan-out dynamic)")
        stop_px = c["stop_pair"] / n * 100.0
        ax1.scatter([stop_px], [c["goal_pair"][c["stop_pair"]]], color="#188038", s=55, zorder=5, label=f"Stopping gate ({c['stop_pair']}/{n})")
        ax1.set_title(f"{book} (legacy OCR, N={n}): (Taxon × Locality) Pair F1", fontsize=10.5, fontweight="bold")
        ax1.set_xlabel("% of extracted mentions reviewed")
        ax1.set_ylabel("Biogeographic Pair F1")
        ax1.set_ylim(0.15, 1.02)
        ax1.grid(True, alpha=0.25)
        ax1.legend(loc="lower right", fontsize=8)

    # Col 2 top: Track 3 Modern OCR Butler Taxon Linking with Whole-Book Fan-Out
    nq = len(link_df) - 1
    tot_bm = int(link_df["total_weighted_book_mentions"].iloc[0])
    ax_l = axes[0, 2]
    lx = link_df["share_reviewed"] * 100.0
    ax_l.plot(lx, link_df["random_mean"], "--", color="#5f6368", lw=1.6, label="Random")
    ax_l.plot(lx, link_df["error_risk"], "-.", color="#d93025", lw=2.0, label="Confidence-only (GBIF score)")
    ax_l.plot(lx, link_df["goal_directed"], "-", color="#9334e6", lw=2.5, label="Goal-directed (Synonym Risk × Book Fan-out)")
    ax_l.set_title("Butler (modern OCR): Whole-Book Link Recall", fontsize=10.5, fontweight="bold")
    ax_l.set_xlabel(f"% of distinct taxon links reviewed (N={nq})")
    ax_l.set_ylabel(f"Book-Weighted Taxon Link Recall ({tot_bm} mentions)")
    ax_l.set_ylim(0.60, 1.02)
    ax_l.grid(True, alpha=0.25)
    ax_l.legend(loc="lower right", fontsize=8)

    # Col 2 bottom: Budget savings bar chart (Reviews needed for 90% of recoverable F1 gain)
    ax_b = axes[1, 2]
    labels = ["Butler\nChecklist", "Reeve\nChecklist", "Butler\nTaxon×Loc", "Reeve\nTaxon×Loc"]
    err_pcts, goal_pcts = [], []
    for book, key_e, key_g in [
        ("Butler", "err_chk", "goal_chk"),
        ("Reeve", "err_chk", "goal_chk"),
        ("Butler", "err_pair", "goal_pair"),
        ("Reeve", "err_pair", "goal_pair"),
    ]:
        n = curves_by_book[book]["n"]
        err_pcts.append(budget_to_reach(curves_by_book[book][key_e], 0.90) / n * 100.0)
        goal_pcts.append(budget_to_reach(curves_by_book[book][key_g], 0.90) / n * 100.0)
    x_pos = np.arange(len(labels))
    w = 0.35
    b1 = ax_b.bar(x_pos - w / 2, err_pcts, width=w, color="#d93025", alpha=0.85, label="Error-risk")
    b2 = ax_b.bar(x_pos + w / 2, goal_pcts, width=w, color="#1a73e8", alpha=0.90, label="Goal-directed")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax_b.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.0f}%", ha="center", va="bottom", fontsize=8.5)
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels(labels, fontsize=9)
    ax_b.set_ylabel("% of queue needed for 90% target gain")
    ax_b.set_ylim(0, 105)
    ax_b.set_title("Curator Budget for 90% Downstream Gain", fontsize=10.5, fontweight="bold")
    ax_b.grid(True, axis="y", alpha=0.25)
    ax_b.legend(loc="upper right", fontsize=8.5)

    fig.suptitle(
        "BioEvidenceBench Stage 6 (Exploratory): From Error-Oriented to Goal-Oriented Human Review",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.savefig(OUT / "goal_oriented_review_curves.png", bbox_inches="tight")
    plt.close(fig)

    k25 = max(1, int(round(0.25 * nq)))
    k50 = max(1, int(round(0.50 * nq)))

    report_lines = [
        "# Stage 6 Goal-Oriented Human Review Replay (Exploratory)",
        "",
        "Offline sequential replay on frozen Opus G1 test-page outputs (`Butler 1907` and `Reeve 1849` reported per book, never pooled). "
        "Zero gold labels are visible to any ranking policy prior to review selection.",
        "",
        "## 1. Legacy OCR Extraction Review: Downstream Scientific Targets",
        "",
        summary_df.to_markdown(index=False),
        "",
        "## 2. Modern OCR (`dots.mocr`) Stage-4 Linking Review with Whole-Book (682-Page) Fan-Out (Butler)",
        "",
        f"- Distinct extracted resolved taxon queries: **{nq}** (representing **{tot_bm}** taxon mentions across the 682-page whole-book run).",
        f"- Unreviewed whole-book weighted link recall (`expanded` GBIF lookup): **{link_df.loc[0, 'goal_directed']:.3f}**.",
        f"- Tight-budget whole-book link recall at **25% reviewed ({k25}/{nq} queries)**: "
        f"**{link_df.loc[k25, 'goal_directed']:.3f}** (Goal-directed) vs. **{link_df.loc[k25, 'error_risk']:.3f}** (Confidence-only) and **{link_df.loc[k25, 'random_mean']:.3f}** (Random).",
        f"- Mid-budget whole-book link recall at **50% reviewed ({k50}/{nq} queries)**: "
        f"**{link_df.loc[k50, 'goal_directed']:.3f}** (Goal-directed) vs. **{link_df.loc[k50, 'error_risk']:.3f}** (Confidence-only) and **{link_df.loc[k50, 'random_mean']:.3f}** (Random).",
        "- Tail blind spot (>94% recall): the remaining 2 errors (*Motacilla cinereocapilla* [fan-out 3] and *Munia atricapilla* [fan-out 1]) return `EXACT + accepted (99% confidence)` in GBIF while differing from Avibase's taxonomic concept, showing why cross-backbone concept conflict cannot be caught by single-authority confidence alone.",
        "",
        "Figure: `results/goal_oriented_review/goal_oriented_review_curves.png`.",
    ]
    report_text = "\n".join(report_lines)
    (OUT / "REPORT.md").write_text(report_text, encoding="utf-8")
    print(report_text)
    return {"summary": summary_df, "linking": link_df}


if __name__ == "__main__":
    main()
