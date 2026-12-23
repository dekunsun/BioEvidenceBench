"""Checks suggested by independent reviews of the draft (exploratory; DEVIATIONS.md, entry of
2026-12-23 "Checks suggested by independent reviews", written before they were computed).
No model call; per book; the frozen exact-matching analysis on median page CER stays primary.

  (a) CER aggregation: median, mean and mention-weighted mean of page CERs
  (b) mentions printed with a ligature, and survival on the other mentions
  (c) lenient F1 (span overlap, no value check) in place of value F1
  (d) the adequate set and false rejections with ligatures folded
  (e) flagged legacy-OCR errors: shared with the second model; gold mention not intact in legacy OCR
  (f) gold strings that no OCR version reproduces (facts about the texts; no label is changed)
  (g) distinct taxon names with no mention intact, beside the mention counts

    python studies/proxy-validity-audit/scripts/reviewer_checks.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from common_aims import BOOKS, ROOT, TABLES   # puts src/ on the path
import analysis
import score
import cross_representation as cr

HEADLINE = {"Butler": 0.005, "Reeve": 0.02}


def main() -> None:
    d = pd.read_csv(TABLES / "ocr_ladder_per_page.csv")
    m = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv").query("split == 'test'")
    m = m[m.field.isin(score.PRIMARY_FIELDS) & m.ocr.isin(d.ocr.unique())].copy()
    m["lig"] = m.gold_text.str.contains("[æœÆŒ]")
    down = pd.read_csv(ROOT / "results" / "ocr_ladder" / "downstream.csv").query("ocr != 'expert'")
    rows = []

    def add(book, check, item, value, note=""):
        rows.append({"book": book, "check": check, "item": item, "value": value, "note": note})

    for book in BOOKS:
        b, mb = d[d.book == book], m[m.book == book]
        g = b.groupby("ocr").agg(tp=("tp", "sum"), fp=("fp", "sum"), fn=("fn", "sum"), kept=("pres_num", "sum"), n=("pres_den", "sum"),
                                 median=("page_cer", "median"), mean=("page_cer", "mean"))
        g["weighted"] = b.assign(w=b.page_cer * b.pres_den).groupby("ocr").w.sum() / g.n
        g["f1"] = 2 * g.tp / (2 * g.tp + g.fp + g.fn)
        g["rate"] = g.kept / g.n
        g["rate_folded"] = mb.groupby("ocr").preserved_folded.mean()
        # (a)
        for agg in ("median", "mean", "weighted"):
            add(book, "a CER aggregation", f"rho(F1, page CER), {agg} of page CERs", round(float(spearmanr(g.f1, g[agg]).statistic), 2))
            for t in (0.005, 0.01, 0.02):
                p = g[g[agg] < t]
                add(book, "a CER aggregation", f"{agg} under {100 * t:g}%: passing; of these under 90% of mentions",
                    f"{len(p)}; {int((p.rate < 0.9).sum())}")
            add(book, "a CER aggregation", f"lowest {agg} page CER (%)", round(100 * float(g[agg].min()), 2))
        # (b)
        one = mb[mb.ocr == mb.ocr.iloc[0]]
        add(book, "b ligature mentions", "mentions printed with a ligature, by field",
            "; ".join(f"{k} {v}" for k, v in one[one.lig].field.value_counts().items()), f"of {len(one)} primary mentions")
        add(book, "b ligature mentions", "distinct strings among them", "; ".join(sorted(one[one.lig].gold_text.map(score.norm_value).unique())))
        other = mb[~mb.lig].groupby("ocr").preserved.agg(["sum", "size"])
        other["rate"] = other["sum"] / other["size"]
        for t in (0.005, 0.01, 0.02):
            p = other.loc[g.index[g["median"] < t]]
            add(book, "b ligature mentions", f"median under {100 * t:g}%: passing; under 90% on the mentions without a ligature",
                f"{len(p)}; {int((p.rate < 0.9).sum())}",
                (f"range kept {100 * p.rate.min():.1f}-{100 * p.rate.max():.1f}% of {int(p['size'].iloc[0])}" if len(p) else ""))
        # (c)
        dw = down[down.book == book].set_index("ocr")
        add(book, "c lenient F1", "rho(lenient F1, median page CER)", round(float(spearmanr(dw.lenient_F1, dw.median_page_cer).statistic), 2))
        add(book, "c lenient F1", "rho(lenient F1, mention survival)", round(float(spearmanr(dw.lenient_F1, dw.preserved).statistic), 2))
        add(book, "c lenient F1", "lenient F1 range over 24 versions", f"{dw.lenient_F1.min():.3f}-{dw.lenient_F1.max():.3f}")
        # (d)
        for t in (0.005, 0.01, 0.02):
            ad, adf, ok = g.rate >= 0.9, g.rate_folded >= 0.9, g["median"] < t
            add(book, "d folded adequate set", f"median under {100 * t:g}%: adequate rejected, exact; folded",
                f"{int((ad & ~ok).sum())} of {int(ad.sum())}; {int((adf & ~ok).sum())} of {int(adf.sum())}")
        # (e)
        fl = pd.read_csv(ROOT / "results" / "analysis_test_main" / "rq4_flags.csv")
        fl = fl[(fl.condition == "G1") & fl.field.isin(score.PRIMARY_FIELDS) & (fl.version == "legacy")].sort_values(["page_id", "i"]).reset_index(drop=True)
        sec = pd.read_csv(cr.SECOND_TEXT)
        sec = sec[(sec.condition == "G1") & sec.field.isin(score.PRIMARY_FIELDS) & (sec.version == "legacy")]
        same = cr.value_match(fl, sec)
        e = fl[(fl.book == book) & fl.flagged.astype(bool) & (fl.outcome != "tp_value")]
        add(book, "e flagged errors", "flagged records that are wrong", len(e))
        add(book, "e flagged errors", "of these, the second model returned the same value", int(same[e.index].sum()),
            "the frozen plan's falsifier: 'most flagged errors are shared by both models'")
        leg = mb[mb.ocr == "legacy (BHL)"]
        intact = {(r.page_id, r.field, r.start, r.end): bool(r.preserved) for r in leg.itertuples()}
        hit = e[e.gold_text.notna()]
        broken = 0
        for r in hit.itertuples():
            cand = [k for k in intact if k[0] == r.page_id and k[1] == r.field and k[2] < r.m_end and r.m_start < k[3]]
            broken += bool(cand) and not any(intact[k] for k in cand)
        add(book, "e flagged errors", "of these, overlap a gold mention that is not intact in the legacy OCR", broken,
            f"{len(e) - len(hit)} flagged errors overlap no gold mention")
        # (f)
        tx = mb[mb.field == "taxon"]
        rep = tx.groupby(["page_id", "start", "gold_text"]).preserved.sum()
        for (pid, st, gt), k in rep[rep == 0].items():
            alt = tx[(tx.page_id == pid) & (tx.start == st) & ~tx.missing].ocr_text.map(score.norm_value).value_counts()
            add(book, "f gold strings reproduced by no version", f"{gt} (page {pid})", f"0 of {tx.ocr.nunique()}",
                f"most frequent reading: {alt.index[0]} ({int(alt.iloc[0])} versions)")
        # (g)
        passing = g.index[g["median"] < HEADLINE[book]]
        tx = tx.assign(name=tx.gold_text.map(score.norm_value))
        byname = tx[tx.ocr.isin(passing)].groupby(["ocr", "name"]).preserved.agg(["sum", "size"])
        none = (byname["sum"] == 0).groupby("ocr").sum()
        some = (byname["sum"] < byname["size"]).groupby("ocr").sum()
        add(book, "g distinct names", f"distinct taxon names (of {tx.name.nunique()}) with no mention intact, passing versions at the headline threshold",
            f"{int(none.min())}-{int(none.max())}", f"with at least one mention lost: {int(some.min())}-{int(some.max())}; versions: {len(passing)}")
    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "reviewer_checks.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 95, "display.max_rows", 200):
        print(out.to_string(index=False))


if __name__ == "__main__":
    main()
