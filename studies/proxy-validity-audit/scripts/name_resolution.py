"""What a lost taxon-name mention loses: three separate readings (exploratory; DEVIATIONS.md, entry
of 2026-12-24, written before this was run). Butler, the four OCR versions under 0.5 % median page
CER on all seven test pages.

  orthographic   the string class of the pair (gold string, OCR reading), as in page_sensitivity.py
  nomenclatural  a name-only look-up of both strings in the GBIF backbone (species/match, the look-up
                 the frozen linking analysis uses): same usage key = same taxon; a different key or no
                 match = not the same taxon by this look-up; gold string without a match = not
                 testable (subfamily names are not a rank of the backbone; abbreviated genera do not
                 resolve by name alone). A GBIF match is a signal, not proof of identity.
  extraction     taxon values the frozen extraction returned on these OCR versions that are scored
                 wrong on exact characters but equal the gold value once ligatures are folded

The look-ups are saved in results/gbif_readings/gbif_responses.jsonl with their date and are read
from there afterwards, so this script runs without a network once the file exists. No model call.
Nothing here becomes a scoring rule.

    python studies/proxy-validity-audit/scripts/name_resolution.py
"""
from __future__ import annotations

import re

import pandas as pd
import requests

from common_aims import ROOT, STUDY, TABLES   # puts src/ on the path
import score
from link_taxa import GBIF_MATCH, GbifCache, summarise_response
from page_sensitivity import LIG, classify, load

BOOK, T = "Butler", 0.005
CACHE = STUDY / "results" / "gbif_readings" / "gbif_responses.jsonl"


def fetch(name: str) -> dict:
    r = requests.get(GBIF_MATCH, params={"name": name}, timeout=30, headers={"User-Agent": "name-lookup-script"})
    r.raise_for_status()
    return r.json()


def clean(s: str) -> str:
    """The string as a reader would type it into a look-up: one line, no Markdown marks, no trailing mark."""
    return re.sub(r"\s+", " ", re.sub(r"[*_#]+", "", str(s))).strip(" .,;:")


def main() -> None:
    d, m, _, _ = load()
    full = d[d.book == BOOK].groupby("ocr").page_cer.median()
    four = sorted(full.index[full < T])
    tx = m[(m.book == BOOK) & (m.field == "taxon") & m.ocr.isin(four)].copy()
    lost = tx[~tx.preserved & ~tx.missing].copy()
    cache = GbifCache(CACHE, fetch)
    rows = []
    for (gold, ocr), g in lost.groupby(["gold_text", "ocr_text"]):
        a, b = summarise_response(cache.match(clean(gold))), summarise_response(cache.match(clean(ocr)))
        if a["gbif_match_type"] == "NONE" or not a["gbif_usage_key"]:
            verdict = "not testable: the gold string has no match in the backbone"
        elif b["gbif_usage_key"] and b["gbif_usage_key"] == a["gbif_usage_key"]:
            verdict = "same taxon"
        elif b["gbif_match_type"] == "NONE" or not b["gbif_usage_key"]:
            verdict = "no match for the OCR reading"
        else:
            verdict = "a different taxon"
        rows.append({"gold_string": gold, "ocr_reading": ocr, "orthographic_class": classify(gold, ocr, False),
                     "version_mention_pairs": len(g), "distinct_mentions": g[["page_id", "start"]].drop_duplicates().shape[0],
                     "gold_match": a["gbif_match_type"], "gold_rank": a["gbif_rank"], "gold_key": a["gbif_usage_key"], "gold_gbif_name": a["gbif_name"],
                     "reading_match": b["gbif_match_type"], "reading_rank": b["gbif_rank"], "reading_key": b["gbif_usage_key"],
                     "reading_gbif_name": b["gbif_name"], "nomenclatural_verdict": verdict})
    out = pd.DataFrame(rows).sort_values(["nomenclatural_verdict", "version_mention_pairs"], ascending=[True, False])
    n_missing = int((tx.missing & ~tx.preserved).sum())
    # extraction: taxon values wrong on exact characters, right with ligatures folded
    pred = pd.read_csv(ROOT / "results" / "review_signals" / "predictions.csv")
    pred = pred[(pred.condition == "G1") & (pred.book == BOOK) & pred.field.isin(score.PRIMARY_FIELDS)]
    gold_n = int(m[(m.book == BOOK) & (m.ocr == four[0])].shape[0])
    ext = []
    for o in four:
        p = pred[pred.version == "modern_" + o]
        tp = int((p.outcome == "tp_value").sum())
        fold = lambda s: score.norm_value("" if pd.isna(s) else str(s)).translate(LIG)
        w = p[(p.outcome == "fp_value_wrong") & p.gold_text.notna()]
        k_all = int(sum(fold(v) == fold(g) for v, g in zip(w.value, w.gold_text)))
        k_tax = int(sum(fold(v) == fold(g) for v, g in zip(w[w.field == "taxon"].value, w[w.field == "taxon"].gold_text)))
        f = lambda t: round(2 * t / (len(p) + gold_n), 3)
        ext.append({"ocr": o, "predictions": len(p), "gold_mentions": gold_n, "right_exact": tp, "value_f1_exact": f(tp),
                    "taxon_values_wrong_exact_but_equal_when_folded": k_tax, "all_values_wrong_exact_but_equal_when_folded": k_all,
                    "value_f1_if_folded_values_counted": f(tp + k_all)})
    ext = pd.DataFrame(ext)
    out.to_csv(TABLES / "name_resolution.csv", index=False)
    ext.to_csv(TABLES / "name_resolution_extraction.csv", index=False)
    by = out.groupby("nomenclatural_verdict").agg(pairs=("version_mention_pairs", "sum"), distinct_readings=("ocr_reading", "size")).reset_index()
    cross = out.groupby(["orthographic_class", "nomenclatural_verdict"]).version_mention_pairs.sum().unstack(fill_value=0)
    cross.to_csv(TABLES / "name_resolution_summary.csv")
    with pd.option_context("display.width", 250, "display.max_rows", 100, "display.max_colwidth", 40):
        print(out[["gold_string", "ocr_reading", "orthographic_class", "version_mention_pairs", "gold_rank", "reading_match", "reading_gbif_name", "nomenclatural_verdict"]].to_string(index=False))
        print(by.to_string(index=False), "| lost pairs not located in the OCR text:", n_missing, "| total lost:", int((~tx.preserved).sum()))
        print(cross.to_string())
        print(ext.to_string(index=False))


if __name__ == "__main__":
    main()
