"""Page-composition and matching-rule sensitivity of the audit results, both books (exploratory;
DEVIATIONS.md, entry of 2026-12-23 "Page-composition and matching-rule sensitivity", written before
this script was run). No model call; frozen gold and frozen scorer unchanged; books never pooled.

Definitions used everywhere below, so that two numbers are never read against each other by mistake:

  primary mentions      gold mentions of the five primary fields (taxon, person, locality, institution,
                        date) on the pages of the subset. This is the denominator of "keeps 90 %".
  taxon-name mentions   the taxon rows among them. A different, smaller denominator.
  exact                 the OCR text of the mention equals the gold text under the frozen scorer's
                        value normalisation (case, whitespace, hyphen and quote variants; letters are
                        never changed). Column `preserved` of results/ocr_ladder/mentions.csv.
  folded                the same after spelling out the two ligatures (ae for æ, oe for œ). Column
                        `preserved_folded`, in the table since 2026-11-20.
  passes                median page CER of the OCR version over the pages of the subset is below the
                        threshold.

Outputs (tables/):
  threshold_per_system.csv   one row per book, page set and OCR version: CER, both denominators, counts
                             and rates, pass or fail
  page_subsets.csv           one row per book, subset and threshold
  page_subsets_summary.csv   in how many subsets each statement K1 to K6 holds
  page_influence.csv         mean with a page minus mean without it, per quantity
  taxon_loss_classes.csv     lost taxon-name mentions by class, as pairs, mentions and names

    python studies/proxy-validity-audit/scripts/page_sensitivity.py
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from common_aims import BOOKS, FROZEN_OPUS_RUN, GOLD_TEST, ROOT, TABLES   # puts src/ on the path
import score
from ocr_ladder_intervals import f1

THRESHOLDS = [0.005, 0.01, 0.02]
HEADLINE = {"Butler": 0.005, "Reeve": 0.02}
TARGET = 0.90
DISCUSSED = (8992643, 8992644)
LIG = str.maketrans({"æ": "ae", "œ": "oe"})
ONE = str.maketrans({"œ": "æ"})


def load():
    ocrs = sorted(pd.read_csv(TABLES / "ocr_ladder_per_page.csv").ocr.unique())
    d = pd.read_csv(TABLES / "ocr_ladder_per_page.csv")
    m = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv").query("split == 'test'")
    m = m[m.field.isin(score.PRIMARY_FIELDS) & m.ocr.isin(ocrs)].copy()
    if m.duplicated(["ocr", "page_id", "start", "end", "field"]).any():
        raise SystemExit("a gold mention occurs twice for one OCR version")
    agg = m.groupby(["ocr", "page_id"]).agg(fold_num=("preserved_folded", "sum"), den=("preserved", "size")).reset_index()
    t = m[m.field == "taxon"].groupby(["ocr", "page_id"]).agg(tax_num=("preserved", "sum"), tax_fold=("preserved_folded", "sum"),
                                                               tax_den=("preserved", "size")).reset_index()
    d = d.merge(agg, on=["ocr", "page_id"], how="left").merge(t, on=["ocr", "page_id"], how="left").fillna(
        {"tax_num": 0, "tax_fold": 0, "tax_den": 0})
    if not (d.den == d.pres_den).all():
        raise SystemExit("primary-mention denominators differ between the two source tables")
    bp = score.score_run_detail(FROZEN_OPUS_RUN, GOLD_TEST, "test")["by_page"]
    bp = bp[(bp.condition == "G1") & bp.field.isin(score.PRIMARY_FIELDS)]
    ext = bp.groupby(["version", "page_id"])[["value_tp", "value_fp", "value_fn"]].sum().reset_index()
    fl = pd.read_csv(ROOT / "results" / "analysis_test_main" / "rq4_flags.csv")
    fl = fl[(fl.condition == "G1") & fl.field.isin(score.PRIMARY_FIELDS) & (fl.version == "legacy") & fl.flagged.astype(bool)]
    fl = fl.assign(err=fl.outcome != "tp_value").groupby("page_id").agg(flagged=("err", "size"), flag_err=("err", "sum")).reset_index()
    return d, m, ext, fl


def evaluate(d: pd.DataFrame, ext: pd.DataFrame, fl: pd.DataFrame, pages: list[int]) -> tuple[dict, pd.DataFrame]:
    """All quantities for one book on one set of pages. Returns the subset-level numbers and the
    per-system table they are computed from."""
    b = d[d.page_id.isin(pages)]
    s = b.groupby("ocr").agg(tp=("tp", "sum"), fp=("fp", "sum"), fn=("fn", "sum"), cer=("page_cer", "median"),
                             kept=("pres_num", "sum"), kept_folded=("fold_num", "sum"), primary=("pres_den", "sum"),
                             taxon_kept=("tax_num", "sum"), taxon_kept_folded=("tax_fold", "sum"), taxon=("tax_den", "sum"))
    s["f1"] = f1(s.tp, s.fp, s.fn)
    s["rate"], s["rate_folded"] = s.kept / s.primary, s.kept_folded / s.primary
    s["taxon_rate"], s["taxon_rate_folded"] = s.taxon_kept / s.taxon, s.taxon_kept_folded / s.taxon
    out = {"pages": len(pages), "primary_mentions": int(s.primary.iloc[0]), "taxon_mentions": int(s.taxon.iloc[0])}
    r_cer, r_surv, r_fold = (spearmanr(s.f1, -s.cer).statistic, spearmanr(s.f1, s.rate).statistic,
                             spearmanr(s.f1, s.rate_folded).statistic)
    out.update(rho_cer=round(float(-r_cer), 4), rho_survival=round(float(r_surv), 4), rho_survival_folded=round(float(r_fold), 4),
               diff=round(float(r_surv - r_cer), 4), diff_folded=round(float(r_fold - r_cer), 4))
    for v, name in [("legacy", "f1_legacy"), ("modern_dots-mocr", "f1_modern"), ("expert", "f1_expert")]:
        e = ext[(ext.version == v) & ext.page_id.isin(pages)]
        out[name] = round(float(f1(e.value_tp.sum(), e.value_fp.sum(), e.value_fn.sum())), 4)
    f = fl[fl.page_id.isin(pages)]
    out.update(flagged=int(f.flagged.sum()), flag_errors=int(f.flag_err.sum()),
               flag_error_share=round(float(f.flag_err.sum() / max(f.flagged.sum(), 1)), 4))
    return out, s


def at_threshold(s: pd.DataFrame, t: float) -> dict:
    ok = s.cer < t
    p = s[ok]
    adequate = s.rate >= TARGET
    rng = lambda c: f"{int(p[c].min())}-{int(p[c].max())}" if len(p) else ""
    return {"threshold": t, "passing": int(ok.sum()),
            "passing_under_90_primary": int((p.rate < TARGET).sum()), "passing_under_90_primary_folded": int((p.rate_folded < TARGET).sum()),
            "adequate_primary": int(adequate.sum()), "adequate_rejected": int((adequate & ~ok).sum()),
            "passing_under_90_taxon": int((p.taxon_rate < TARGET).sum()), "passing_under_90_taxon_folded": int((p.taxon_rate_folded < TARGET).sum()),
            "taxon_kept_range": rng("taxon_kept"), "taxon_kept_range_folded": rng("taxon_kept_folded"),
            "min_primary_rate_passing": round(float(p.rate.min()), 4) if len(p) else np.nan,
            "min_taxon_rate_passing": round(float(p.taxon_rate.min()), 4) if len(p) else np.nan}


def statements(r: dict) -> dict:
    """K1 to K6 as fixed in DEVIATIONS.md. None = not applicable (no version passes)."""
    some = r["passing"] > 0
    return {"K1": (r["passing_under_90_primary"] >= 1) if some else None,
            "K1f": (r["passing_under_90_primary_folded"] >= 1) if some else None,
            "K2": (r["passing_under_90_taxon"] >= 1) if some else None,
            "K2f": (r["passing_under_90_taxon_folded"] >= 1) if some else None,
            "K3": (2 * r["adequate_rejected"] >= r["adequate_primary"]) if r["adequate_primary"] else None,
            "K4": r["diff"] > 0, "K4f": r["diff_folded"] > 0,
            "K5": r["flag_error_share"] > 1 / 3, "K6": r["f1_modern"] - r["f1_legacy"] >= 0.10}


LABEL = {"K1": "a passing version keeps under 90% of primary mentions (exact)",
         "K1f": "a passing version keeps under 90% of primary mentions (ligatures folded)",
         "K2": "a passing version keeps under 90% of taxon-name mentions (exact)",
         "K2f": "a passing version keeps under 90% of taxon-name mentions (ligatures folded)",
         "K3": "the threshold rejects at least half of the versions that keep 90% of primary mentions",
         "K4": "F1 tracks mention survival (exact) more closely than page CER",
         "K4f": "F1 tracks mention survival (ligatures folded) more closely than page CER",
         "K5": "more than a third of flagged legacy-OCR records are wrong",
         "K6": "modern OCR gains at least 0.10 F1 over legacy OCR"}


def classify(gold: str, ocr: str, missing: bool) -> str:
    if missing:
        return "1 not located in the OCR text"
    g, o = score.norm_value(gold), score.norm_value(ocr)
    if g.translate(LIG) == o.translate(LIG):
        return "2 ligature spelled out"
    squash = lambda x: x.translate(LIG).replace(" ", "").rstrip("*†‡")
    if squash(g) == squash(o):
        return "3 layout only (letter-spacing, footnote mark)"
    one = lambda x: squash(x.translate(ONE).replace("oe", "ae"))
    if one(g) == one(o):
        return "4 æ and œ interchanged"
    return "5 letters changed"


def main() -> None:
    d, m, ext, fl = load()
    per_system, subsets, influence, summary, classes = [], [], [], [], []
    for book in BOOKS:
        db = d[d.book == book]
        pages = sorted(int(p) for p in db.page_id.unique())
        drops = [()] + [c for k in ((1, 2, 3) if book == "Butler" else (1, 2)) for c in combinations(pages, k)]
        book_rows = []
        for drop in drops:
            keep = [p for p in pages if p not in drop]
            base, s = evaluate(db, ext, fl, keep)
            name = "all pages" if not drop else "without " + " ".join(str(p) for p in drop)
            if not drop or drop == DISCUSSED:
                for o, r in s.sort_values("cer").iterrows():
                    per_system.append({"book": book, "pages_used": name, "n_pages": len(keep), "ocr": o,
                                       "median_page_cer": round(float(r.cer), 4), "passes_0.5%": bool(r.cer < 0.005),
                                       "passes_1%": bool(r.cer < 0.01), "passes_2%": bool(r.cer < 0.02),
                                       "primary_mentions": int(r.primary), "primary_kept_exact": int(r.kept),
                                       "primary_kept_folded": int(r.kept_folded), "primary_rate_exact": round(float(r.rate), 4),
                                       "primary_rate_folded": round(float(r.rate_folded), 4),
                                       "keeps_90%_of_primary_exact": bool(r.rate >= TARGET),
                                       "taxon_mentions": int(r.taxon), "taxon_kept_exact": int(r.taxon_kept),
                                       "taxon_kept_folded": int(r.taxon_kept_folded), "taxon_rate_exact": round(float(r.taxon_rate), 4),
                                       "taxon_rate_folded": round(float(r.taxon_rate_folded), 4), "value_f1": round(float(r.f1), 4)})
            for t in THRESHOLDS:
                r = {"book": book, "left_out": len(drop), "subset": name, **base, **at_threshold(s, t)}
                r.update(statements(r))
                subsets.append(r)
                if t == HEADLINE[book]:
                    book_rows.append((drop, r))
        # how often each statement holds, at the headline threshold, by number of pages left out
        for k in sorted({len(dr) for dr, _ in book_rows}):
            rs = [r for dr, r in book_rows if len(dr) == k]
            for key, text in LABEL.items():
                v = [r[key] for r in rs]
                summary.append({"book": book, "threshold": HEADLINE[book], "pages_left_out": k, "subsets": len(rs), "statement": key,
                                "text": text, "holds": sum(x is True for x in v), "does_not_hold": sum(x is False for x in v),
                                "not_applicable": sum(x is None for x in v)})
        # influence of each page over the leave-one and leave-two subsets
        lo = [(dr, r) for dr, r in book_rows if 1 <= len(dr) <= 2]
        for q in ["passing", "passing_under_90_primary", "passing_under_90_taxon", "adequate_rejected", "min_taxon_rate_passing",
                  "rho_cer", "rho_survival", "diff", "f1_legacy", "f1_modern", "flag_error_share"]:
            for p in pages:
                w = [r[q] for dr, r in lo if p not in dr and not pd.isna(r[q])]
                wo = [r[q] for dr, r in lo if p in dr and not pd.isna(r[q])]
                influence.append({"book": book, "threshold": HEADLINE[book], "quantity": q, "page_id": p,
                                  "mean_with_page": round(float(np.mean(w)), 4), "mean_without_page": round(float(np.mean(wo)), 4),
                                  "with_minus_without": round(float(np.mean(w) - np.mean(wo)), 4)})
        # lost taxon-name mentions by class
        tx = m[(m.book == book) & (m.field == "taxon")].copy()
        full = evaluate(db, ext, fl, pages)[1]
        passing = set(full.index[full.cer < HEADLINE[book]])
        lost = tx[~tx.preserved].copy()
        lost["klass"] = [classify(g, "" if pd.isna(o) else o, bool(mi)) for g, o, mi in zip(lost.gold_text, lost.ocr_text, lost.missing)]
        lost["name"] = lost.gold_text.map(score.norm_value)
        lost["mention"] = lost.page_id.astype(str) + ":" + lost.start.astype(str)
        for scope, sub, n_ver in [("versions passing the headline threshold", lost[lost.ocr.isin(passing)], len(passing)),
                                  ("all 24 versions", lost, tx.ocr.nunique())]:
            total_pairs = n_ver * tx[tx.ocr == tx.ocr.iloc[0]].shape[0]
            for kl, g in list(sub.groupby("klass")) + [("all lost", sub)]:
                top = g.groupby("name").size().sort_values(ascending=False)
                classes.append({"book": book, "scope": scope, "versions": n_ver, "class": kl, "version_mention_pairs": len(g),
                                "share_of_all_pairs_%": round(100 * len(g) / total_pairs, 1), "distinct_gold_mentions": g.mention.nunique(),
                                "distinct_names": g.name.nunique(),
                                "pairs_from_two_most_frequent_names": int(top.head(2).sum()),
                                "two_most_frequent_names": "; ".join(top.head(2).index)})
        n_tax = tx[tx.ocr == tx.ocr.iloc[0]]
        lig = n_tax.gold_text.str.contains("[æœÆŒ]")
        classes.append({"book": book, "scope": "gold", "versions": 0, "class": "taxon-name mentions printed with a ligature",
                        "version_mention_pairs": 0, "share_of_all_pairs_%": round(100 * lig.mean(), 1),
                        "distinct_gold_mentions": int(lig.sum()), "distinct_names": int(n_tax[lig].gold_text.map(score.norm_value).nunique()),
                        "pairs_from_two_most_frequent_names": 0,
                        "two_most_frequent_names": f"{len(n_tax)} taxon-name mentions, {n_tax.gold_text.map(score.norm_value).nunique()} distinct names"})

    pd.DataFrame(per_system).to_csv(TABLES / "threshold_per_system.csv", index=False)
    pd.DataFrame(subsets).to_csv(TABLES / "page_subsets.csv", index=False)
    pd.DataFrame(summary).to_csv(TABLES / "page_subsets_summary.csv", index=False)
    pd.DataFrame(influence).to_csv(TABLES / "page_influence.csv", index=False)
    pd.DataFrame(classes).to_csv(TABLES / "taxon_loss_classes.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 70, "display.max_rows", 400):
        sm = pd.DataFrame(summary)
        print(sm.drop(columns=["text"]).to_string(index=False))
        print(pd.DataFrame(classes).to_string(index=False))


if __name__ == "__main__":
    main()
