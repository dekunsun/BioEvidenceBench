"""Fixed systems against re-selected systems, and mentions against distinct names (exploratory;
DEVIATIONS.md, entry of 2026-12-24, written before this was run). Butler, 0.5 % threshold.

Removing pages changes two things at once: the pages, and which OCR versions are under the CER
threshold. This script reports both sets side by side for all seven pages, each of the 7
leave-one-page-out subsets and each of the 21 leave-two-pages-out subsets:

  fixed four    the four versions under 0.5 % median page CER on all seven pages, whatever the subset
  re-selected   the versions under 0.5 % median page CER on that subset

Two denominators, never to be read against each other: PRIMARY mentions (five fields; the 90 %
target of the audit is on these) and TAXON-NAME mentions (a subset; descriptive).
It also counts taxon names per mention and per distinct name.

    python studies/proxy-validity-audit/scripts/fixed_systems.py
"""
from __future__ import annotations

from itertools import combinations

import pandas as pd

from common_aims import TABLES   # puts src/ on the path
import score
from page_sensitivity import load

BOOK, T, TARGET = "Butler", 0.005, 0.90


def describe(s: pd.DataFrame) -> dict:
    if not len(s):
        return {"versions": 0}
    pct = lambda a, b: f"{100 * a:.0f}-{100 * b:.0f}"
    return {"versions": len(s),
            "primary_mentions": int(s.primary.iloc[0]), "primary_kept_exact_%": pct(s.rate.min(), s.rate.max()),
            "primary_kept_folded_%": pct(s.rate_folded.min(), s.rate_folded.max()),
            "under_90_primary_exact": int((s.rate < TARGET).sum()), "under_90_primary_folded": int((s.rate_folded < TARGET).sum()),
            "taxon_mentions": int(s.taxon.iloc[0]),
            "taxon_kept_exact": f"{int(s.taxon_kept.min())}-{int(s.taxon_kept.max())}", "taxon_kept_exact_%": pct(s.taxon_rate.min(), s.taxon_rate.max()),
            "taxon_kept_folded": f"{int(s.taxon_kept_folded.min())}-{int(s.taxon_kept_folded.max())}",
            "taxon_kept_folded_%": pct(s.taxon_rate_folded.min(), s.taxon_rate_folded.max()),
            "under_90_taxon_exact": int((s.taxon_rate < TARGET).sum()), "under_90_taxon_folded": int((s.taxon_rate_folded < TARGET).sum())}


def per_system(d: pd.DataFrame, pages: list[int]) -> pd.DataFrame:
    b = d[d.page_id.isin(pages)]
    s = b.groupby("ocr").agg(cer=("page_cer", "median"), kept=("pres_num", "sum"), kept_folded=("fold_num", "sum"), primary=("pres_den", "sum"),
                             taxon_kept=("tax_num", "sum"), taxon_kept_folded=("tax_fold", "sum"), taxon=("tax_den", "sum"))
    s["rate"], s["rate_folded"] = s.kept / s.primary, s.kept_folded / s.primary
    s["taxon_rate"], s["taxon_rate_folded"] = s.taxon_kept / s.taxon, s.taxon_kept_folded / s.taxon
    return s


def main() -> None:
    d, m, _, _ = load()
    d = d[d.book == BOOK]
    tx = m[(m.book == BOOK) & (m.field == "taxon")].assign(name=lambda x: x.gold_text.map(score.norm_value))
    pages = sorted(int(p) for p in d.page_id.unique())
    full = per_system(d, pages)
    four = sorted(full.index[full.cer < T])
    rows, names = [], []
    for drop in [()] + [c for k in (1, 2) for c in combinations(pages, k)]:
        keep = [p for p in pages if p not in drop]
        s = per_system(d, keep)
        label = "all seven pages" if not drop else "without " + " ".join(str(p) for p in drop)
        base = {"subset": label, "left_out": len(drop), "pages": len(keep)}
        rows.append({**base, "set": "fixed four", "of_the_fixed_four_still_passing": int((s.loc[four].cer < T).sum()), **describe(s.loc[four])})
        rows.append({**base, "set": "re-selected", "of_the_fixed_four_still_passing": int((s.loc[four].cer < T).sum()), **describe(s[s.cer < T])})
        t = tx[tx.page_id.isin(keep)]
        for o in four:
            g = t[t.ocr == o]
            by = g.groupby("name").preserved.agg(["sum", "size"])
            lost = (by["size"] - by["sum"]).sort_values(ascending=False)
            n_lost = int(lost.sum())
            names.append({**base, "ocr": o, "taxon_mentions": len(g), "mentions_kept": int(g.preserved.sum()),
                          "mention_share_%": round(100 * g.preserved.mean(), 1), "distinct_names": len(by),
                          "names_with_every_mention_kept": int((by["sum"] == by["size"]).sum()),
                          "names_every_%": round(100 * (by["sum"] == by["size"]).mean(), 1),
                          "names_with_some_mention_kept": int((by["sum"] > 0).sum()), "names_some_%": round(100 * (by["sum"] > 0).mean(), 1),
                          "mentions_lost": n_lost, "names_with_a_loss": int((lost > 0).sum()),
                          "lost_on_two_most_affected_names": int(lost.head(2).sum()), "lost_on_five_most_affected_names": int(lost.head(5).sum()),
                          "two_most_affected_names": "; ".join(lost.head(2).index)})
    out, nm = pd.DataFrame(rows), pd.DataFrame(names)
    out.to_csv(TABLES / "fixed_vs_reselected.csv", index=False)
    nm.to_csv(TABLES / "name_level.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_rows", 200, "display.max_columns", 40):
        cols = ["subset", "set", "versions", "of_the_fixed_four_still_passing", "primary_mentions", "primary_kept_exact_%", "under_90_primary_exact",
                "under_90_primary_folded", "taxon_mentions", "taxon_kept_exact", "taxon_kept_exact_%", "taxon_kept_folded_%", "under_90_taxon_exact", "under_90_taxon_folded"]
        print(out[out.left_out <= 1][cols].to_string(index=False))
        print(out[out.subset == "without 8992643 8992644"][cols].to_string(index=False))
        for k in (1, 2):
            f = out[(out.left_out == k) & (out.set == "fixed four")]
            r = out[(out.left_out == k) & (out.set == "re-selected")]
            print(f"leave {k} out, {len(f)} subsets. fixed four: all four under 90% of taxon-name mentions in {(f.under_90_taxon_exact == 4).sum()}, "
                  f"at least three in {(f.under_90_taxon_exact >= 3).sum()}; folded all four in {(f.under_90_taxon_folded == 4).sum()}; "
                  f"at least one under 90% of primary mentions in {(f.under_90_primary_exact >= 1).sum()} (folded {(f.under_90_primary_folded >= 1).sum()}); "
                  f"all four still pass in {(f.of_the_fixed_four_still_passing == 4).sum()}, none in {(f.of_the_fixed_four_still_passing == 0).sum()}. "
                  f"re-selected: some version passes in {(r.versions > 0).sum()}; one under 90% primary in {(r.under_90_primary_exact >= 1).sum()}; "
                  f"one under 90% taxon in {(r.under_90_taxon_exact >= 1).sum()}")
        print(nm[nm.left_out == 0].drop(columns=["subset", "left_out", "pages"]).to_string(index=False))
        a = nm[nm.left_out > 0]
        print("across the 28 subsets, per version: mention share %", a.groupby("ocr")["mention_share_%"].agg(["min", "max"]).to_dict("index"))
        print("names with every mention kept %", a.groupby("ocr")["names_every_%"].agg(["min", "max"]).to_dict("index"))


if __name__ == "__main__":
    main()
