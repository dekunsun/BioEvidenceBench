"""Uniform-error reference for mention survival (exploratory; DEVIATIONS.md, entry of 2026-12-23
"Uniform-error reference", written before this was computed). No model call.

If character errors fell independently and uniformly at a page's CER, a gold mention of L characters
would survive with probability (1 - CER)^L. The mean of that over a version's mentions is what the
page CER and the mention lengths alone imply. A shortfall under 90 % is informative only where it is
more than that. The reference is a description, not a fitted model (errors are not independent, CER
counts insertions, and it is computed on case-folded page text).

    python studies/proxy-validity-audit/scripts/null_model.py
"""
from __future__ import annotations

import pandas as pd
from scipy.stats import spearmanr

from common_aims import BOOKS, ROOT, TABLES   # puts src/ on the path
import score

TARGET = 0.90
THRESHOLDS = [0.005, 0.01, 0.02]


def main() -> None:
    d = pd.read_csv(TABLES / "ocr_ladder_per_page.csv")
    f1 = d.groupby(["book", "ocr"])[["tp", "fp", "fn"]].sum()
    f1 = (2 * f1.tp / (2 * f1.tp + f1.fp + f1.fn)).rename("f1")
    m = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv").query("split == 'test'")
    m = m[m.field.isin(score.PRIMARY_FIELDS) & m.ocr.isin(d.ocr.unique())].merge(d[["ocr", "page_id", "page_cer"]], on=["ocr", "page_id"])
    m["length"] = m.gold_text.map(lambda s: len(score.norm_value(s)))
    m["p"] = (1 - m.page_cer) ** m.length
    rows, summ = [], []
    for book in BOOKS:
        b = m[m.book == book]
        cer = d[d.book == book].groupby("ocr").page_cer.median()
        tx = b[b.field == "taxon"]
        t = pd.DataFrame({"median_page_cer": cer,
                          "mentions": b.groupby("ocr").size(), "mean_length": b.groupby("ocr").length.mean().round(1),
                          "expected": b.groupby("ocr").p.mean(), "observed": b.groupby("ocr").preserved.mean(),
                          "observed_folded": b.groupby("ocr").preserved_folded.mean(),
                          "taxon_mentions": tx.groupby("ocr").size(), "taxon_mean_length": tx.groupby("ocr").length.mean().round(1),
                          "taxon_expected": tx.groupby("ocr").p.mean(), "taxon_observed": tx.groupby("ocr").preserved.mean(),
                          "taxon_observed_folded": tx.groupby("ocr").preserved_folded.mean()})
        t["observed_minus_expected"] = t.observed - t.expected
        t["taxon_observed_minus_expected"] = t.taxon_observed - t.taxon_expected
        t["f1"] = f1.loc[book].reindex(t.index)
        t.insert(0, "book", book)
        rows.append(t.round(4).reset_index().rename(columns={"index": "ocr"}).sort_values("median_page_cer"))
        for thr in THRESHOLDS:
            p = t[t.median_page_cer < thr]
            short = p[p.observed < TARGET]
            tshort = p[p.taxon_observed < TARGET]
            summ.append({"book": book, "threshold": thr, "passing": len(p),
                         "passing_under_90_observed": len(short),
                         "of_these_reference_expects_at_least_90": int((short.expected >= TARGET).sum()),
                         "of_these_reference_also_under_90": int((short.expected < TARGET).sum()),
                         "passing_reference_under_90": int((p.expected < TARGET).sum()),
                         "largest_shortfall_below_reference": round(float(p.observed_minus_expected.min()), 4) if len(p) else None,
                         "passing_below_reference": int((p.observed_minus_expected < 0).sum()),
                         "taxon_passing_under_90_observed": len(tshort),
                         "taxon_of_these_reference_expects_at_least_90": int((tshort.taxon_expected >= TARGET).sum()),
                         "taxon_largest_shortfall_below_reference": round(float(p.taxon_observed_minus_expected.min()), 4) if len(p) else None})
        summ.append({"book": book, "threshold": "all 24 versions", "passing": len(t),
                     "passing_under_90_observed": int((t.observed < TARGET).sum()),
                     "of_these_reference_expects_at_least_90": int(((t.observed < TARGET) & (t.expected >= TARGET)).sum()),
                     "of_these_reference_also_under_90": int(((t.observed < TARGET) & (t.expected < TARGET)).sum()),
                     "passing_reference_under_90": int((t.expected < TARGET).sum()),
                     "largest_shortfall_below_reference": round(float(t.observed_minus_expected.min()), 4),
                     "passing_below_reference": int((t.observed_minus_expected < 0).sum()),
                     "rho_f1_expected": round(float(spearmanr(t.f1, t.expected).statistic), 4),
                     "rho_f1_observed": round(float(spearmanr(t.f1, t.observed).statistic), 4),
                     "rho_f1_minus_cer": round(float(spearmanr(t.f1, -t.median_page_cer).statistic), 4)})
    out = pd.concat(rows)
    out.to_csv(TABLES / "null_model_survival.csv", index=False)
    s = pd.DataFrame(summ)
    s.to_csv(TABLES / "null_model_summary.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 100):
        print(s.to_string(index=False))
        print(out[out.median_page_cer < 0.02][["book", "ocr", "median_page_cer", "mean_length", "expected", "observed", "observed_folded",
                                               "taxon_expected", "taxon_observed", "taxon_observed_folded"]].to_string(index=False))


if __name__ == "__main__":
    main()
