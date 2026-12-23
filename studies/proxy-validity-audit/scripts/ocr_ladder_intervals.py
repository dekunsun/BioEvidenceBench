"""Module A (exploratory): page-bootstrap intervals for the OCR-ladder rank correlations, and a
CER threshold acceptance audit. No model call.

    python studies/proxy-validity-audit/scripts/ocr_ladder_intervals.py

Inputs (all committed): results/ocr_ladder/{downstream,pages,mentions}.csv,
results/review_signals/predictions.csv (per-prediction outcomes of the frozen scorer for 23 OCR
versions), results/mistral_ocr_openrouter/raw/*.json and the run 20261120-ocrladder3 (the 24th
version, scored here with score.score_run_detail after rebuilding its page texts with the
fetch script's own ocr_text(); each text is checked against the SHA-256 in the manifest).

Per book (never pooled), over the 24 OCR versions and the test pages:
  1. per-page value-level TP / FP / FN, checked against downstream.csv (|diff| <= 0.001);
  2. Spearman rho of value F1 with -median page CER and with gold-mention preservation, their
     paired difference, and percentile intervals from 2,000 resamples of the test pages
     (the same resampled pages for all 24 versions in each draw);
  3. threshold audit (rule written in DEVIATIONS.md before running): versions whose median
     test-page CER is below 0.25 / 0.5 / 1 / 2 %, and how many of them keep fewer than
     90 / 95 / 99 % of the primary gold mentions intact.
Writes tables/ocr_ladder_per_page.csv, ocr_ladder_intervals.csv, cer_threshold_audit.csv.
"""
from __future__ import annotations

from itertools import combinations_with_replacement
from math import lgamma, log

import hashlib
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from common_aims import BOOKS, FROZEN_OPUS_RUN, GOLD_TEST, ROOT, SEED, TABLES, ocr_name
import score
from common import TEXT
from fetch_mistral_ocr_openrouter import ocr_text

LADDER = ROOT / "results" / "ocr_ladder"
MISTRAL = ROOT / "results" / "mistral_ocr_openrouter"
MISTRAL_VERSION = "modern_mistral-ocr-openrouter"
MISTRAL_RUN = "20261120-ocrladder3_claude-opus-5-5_test_G1"
N_BOOT = 2000
CER_THRESHOLDS = [0.0025, 0.005, 0.01, 0.02]
TARGETS = [0.90, 0.95, 0.99]


def rebuild_mistral_texts() -> None:
    """Page texts of the 24th version are not committed; rebuild them from the saved responses."""
    man = pd.read_csv(MISTRAL / "manifest.csv").set_index("PageID")
    out = TEXT / MISTRAL_VERSION
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted((MISTRAL / "raw").glob("*.json")):
        text = ocr_text(json.loads(f.read_text(encoding="utf-8")))
        pid = int(f.stem)
        if hashlib.sha256(text.encode()).hexdigest() != man.loc[pid, "text_sha256"]:
            raise SystemExit(f"Mistral text of page {pid} does not match the manifest hash")
        (out / f"{pid}.txt").write_text(text, encoding="utf-8")


def per_page_counts() -> pd.DataFrame:
    """ocr, book, page_id, tp, fp, fn (value level, primary fields, G1) for the 24 OCR versions."""
    gold = score.load_gold(GOLD_TEST)
    gold = gold[gold.field.isin(score.PRIMARY_FIELDS)]
    pred = pd.read_csv(ROOT / "results" / "review_signals" / "predictions.csv")
    pred = pred[(pred.condition == "G1") & pred.field.isin(score.PRIMARY_FIELDS)
                & ~pred.version.isin(["modern_dots-mocr_plain", "expert"])
                & ~pred.outcome.astype(str).str.startswith("set_aside")]
    pred["ocr"] = pred.version.map(ocr_name)
    pages = pd.read_csv(ROOT / "data" / "sample_split.csv").query("split == 'test'")[["PageID", "book"]]
    n_gold = gold.groupby("page_id").size()
    rows = []
    for ocr, g in pred.groupby("ocr"):
        tp = g[g.outcome == "tp_value"].groupby("page_id").size()
        n = g.groupby("page_id").size()
        for p in pages.itertuples():
            t = int(tp.get(p.PageID, 0))
            rows.append({"ocr": ocr, "book": p.book, "page_id": int(p.PageID), "tp": t,
                         "fp": int(n.get(p.PageID, 0)) - t, "fn": int(n_gold.get(p.PageID, 0)) - t})
    # 24th version: scored here with the frozen scorer
    bp = score.score_run_detail(MISTRAL_RUN, GOLD_TEST, "test")["by_page"]
    bp = bp[(bp.condition == "G1") & bp.field.isin(score.PRIMARY_FIELDS) & (bp.version == MISTRAL_VERSION)]
    bp = bp.groupby(["book", "page_id"], as_index=False)[["value_tp", "value_fp", "value_fn"]].sum()
    for r in bp.itertuples():
        rows.append({"ocr": ocr_name(MISTRAL_VERSION), "book": r.book, "page_id": int(r.page_id),
                     "tp": int(r.value_tp), "fp": int(r.value_fp), "fn": int(r.value_fn)})
    return pd.DataFrame(rows)


def f1(tp, fp, fn):
    d = 2 * tp + fp + fn
    return np.where(d > 0, 2 * tp / np.where(d > 0, d, 1), 0.0)


def main() -> None:
    rebuild_mistral_texts()
    cnt = per_page_counts()
    cer = pd.read_csv(LADDER / "pages.csv").query("split == 'test'")[["ocr", "page_id", "page_cer"]]
    m = pd.read_csv(LADDER / "mentions.csv").query("split == 'test'")
    m = m[m.field.isin(score.PRIMARY_FIELDS)]
    pres = m.groupby(["ocr", "page_id"]).preserved.agg(pres_num="sum", pres_den="size").reset_index()
    tax = m[m.field == "taxon"].groupby(["ocr", "book"]).preserved.agg(taxon_intact="sum", taxon_total="size")
    d = cnt.merge(cer, on=["ocr", "page_id"], how="left").merge(pres, on=["ocr", "page_id"], how="left")
    if d[["page_cer", "pres_num"]].isna().any().any():
        raise SystemExit("a page lacks CER or preservation")
    d.sort_values(["book", "ocr", "page_id"]).to_csv(TABLES / "ocr_ladder_per_page.csv", index=False)

    # 1. agreement with the committed table
    ref = pd.read_csv(LADDER / "downstream.csv").query("ocr != 'expert'").set_index(["ocr", "book"])
    tot = d.groupby(["ocr", "book"])[["tp", "fp", "fn"]].sum()
    tot["f1"] = f1(tot.tp, tot.fp, tot.fn)
    worst = (tot.f1.round(3) - ref.value_F1.reindex(tot.index)).abs().max()
    n_ocr = tot.reset_index().groupby("book").ocr.nunique().to_dict()
    print(f"OCR versions per book: {n_ocr}; max |F1 - downstream.csv| = {worst:.4f}")
    if worst > 0.001 or set(n_ocr.values()) != {24}:
        raise SystemExit("per-page counts do not reproduce results/ocr_ladder/downstream.csv")

    rng = np.random.default_rng(SEED)
    out, audit, lopo = [], [], []
    for book in BOOKS:
        b = d[d.book == book]
        ocrs = sorted(b.ocr.unique())
        pages = sorted(b.page_id.unique())
        cube = {c: b.pivot(index="ocr", columns="page_id", values=c).loc[ocrs, pages].to_numpy(float)
                for c in ["tp", "fp", "fn", "page_cer", "pres_num", "pres_den"]}

        def stats(idx):
            F = f1(cube["tp"][:, idx].sum(1), cube["fp"][:, idx].sum(1), cube["fn"][:, idx].sum(1))
            P = cube["pres_num"][:, idx].sum(1) / cube["pres_den"][:, idx].sum(1)
            C = np.median(cube["page_cer"][:, idx], axis=1)
            r_cer = spearmanr(F, -C).statistic
            r_pres = spearmanr(F, P).statistic
            return F, P, C, r_cer, r_pres

        F, P, C, r_cer, r_pres = stats(np.arange(len(pages)))
        # Exact page resampling (DEVIATIONS.md, 2026-12-23): every multiset of pages once, weighted by
        # its multinomial probability, instead of 2,000 random draws.
        n = len(pages)
        sets = list(combinations_with_replacement(range(n), n))
        logw = np.array([lgamma(n + 1) - sum(lgamma(c + 1) for c in np.bincount(ms, minlength=n)) - n * log(n) for ms in sets])
        w_all = np.exp(logw)
        boot = np.array([stats(np.array(ms))[3:] for ms in sets])
        ok = ~np.isnan(boot).any(axis=1)
        w = w_all[ok] / w_all[ok].sum()

        def q(v):
            o = np.argsort(v)
            c = np.cumsum(w[o])
            return v[o][np.searchsorted(c, 0.025)], v[o][min(np.searchsorted(c, 0.975), len(v) - 1)]
        for name, pt, v in [("rho(F1, -page CER)", r_cer, boot[ok, 0]), ("rho(F1, preservation)", r_pres, boot[ok, 1]),
                            ("difference (preservation - (-CER))", r_pres - r_cer, boot[ok, 1] - boot[ok, 0])]:
            lo, hi = q(v)
            out.append({"book": book, "test_pages": len(pages), "ocr_versions": len(ocrs), "statistic": name,
                        "point": round(float(pt), 4), "ci_lo": round(float(lo), 4), "ci_hi": round(float(hi), 4),
                        "resamples_used": int(ok.sum()), "resamples": len(sets),
                        "share_at_or_below_zero": round(float(w[v <= 0].sum()), 4)})
        # 2b. leave one page out (DEVIATIONS.md, second entry of 2026-12-22)
        full = np.arange(len(pages))
        for k, page in enumerate(pages):
            _, _, _, rc, rp = stats(np.delete(full, k))
            lopo.append({"book": book, "page_dropped": int(page), "rho_minus_cer": round(float(rc), 4),
                         "rho_preservation": round(float(rp), 4), "difference": round(float(rp - rc), 4)})
        # 3. threshold audit on the full test pages
        for thr in CER_THRESHOLDS:
            passed = C < thr
            tx = [tax.loc[(o, book)] for o, p in zip(ocrs, passed) if p]
            row = {"book": book, "cer_threshold": thr, "passing": int(passed.sum()),
                   "taxon_intact_range": (f"{int(min(t.taxon_intact for t in tx))}-{int(max(t.taxon_intact for t in tx))}"
                                          f" of {int(tx[0].taxon_total)}") if tx else None,
                   "preservation_max": round(float(P[passed].max()), 3) if passed.any() else None,
                   "passing_versions": "; ".join(o for o, p in zip(ocrs, passed) if p),
                   "preservation_min": round(float(P[passed].min()), 3) if passed.any() else None,
                   "preservation_median": round(float(np.median(P[passed])), 3) if passed.any() else None,
                   "value_f1_min": round(float(F[passed].min()), 3) if passed.any() else None}
            for t in TARGETS:
                row[f"passing_below_{int(t*100)}"] = int((passed & (P < t)).sum())
                row[f"meeting_{int(t*100)}_total"] = int((P >= t).sum())
                row[f"meeting_{int(t*100)}_rejected"] = int((~passed & (P >= t)).sum())
            audit.append(row)
    res = pd.DataFrame(out)
    res.to_csv(TABLES / "ocr_ladder_intervals.csv", index=False)
    lo = pd.DataFrame(lopo)
    lo.to_csv(TABLES / "ocr_ladder_leave_one_page_out.csv", index=False)
    print(lo.groupby("book")[["rho_minus_cer", "rho_preservation", "difference"]].agg(["min", "max"]).to_string())
    print(lo.assign(positive=lo.difference > 0).groupby("book").positive.agg(["sum", "size"]).to_string())
    aud = pd.DataFrame(audit)
    aud.to_csv(TABLES / "cer_threshold_audit.csv", index=False)
    print(res.to_string(index=False))
    print(aud.drop(columns=["passing_versions"]).to_string(index=False))


if __name__ == "__main__":
    main()
