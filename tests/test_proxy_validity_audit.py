"""Regression tests for the proxy-validity audit (studies/proxy-validity-audit).

They read committed tables only and run in a few seconds. What they guard:
  - the two denominators of the threshold audit (primary mentions, taxon-name mentions) are never
    read against each other again;
  - the page subsets are complete and the counts printed in the paper follow from them;
  - printed values are rounded from unrounded ones (no double rounding);
  - every number printed in the paper is covered by a claim, and every claim's checks pass.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "studies" / "proxy-validity-audit" / "scripts"
TABLES = ROOT / "studies" / "proxy-validity-audit" / "tables"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture(scope="module")
def per_system():
    return pd.read_csv(TABLES / "threshold_per_system.csv")


def test_two_denominators_do_not_contradict(per_system):
    """On the five Butler pages left after removing the two discussed pages, every version under
    0.5 % keeps 90 % of the 89 primary mentions while five keep under 90 % of the 25 taxon-name
    mentions. Both are true; they have different denominators."""
    d = per_system[(per_system.book == "Butler") & (per_system.pages_used != "all pages") & per_system["passes_0.5%"]]
    assert len(d) == 8
    assert set(d.primary_mentions) == {89} and set(d.taxon_mentions) == {25}
    assert (d.primary_rate_exact >= 0.90).all()
    assert (d.taxon_rate_exact < 0.90).sum() == 5
    assert (d.taxon_kept_exact.min(), d.taxon_kept_exact.max()) == (18, 24)
    # a rate is always its own count over its own denominator
    assert ((d.primary_kept_exact / d.primary_mentions - d.primary_rate_exact).abs() < 1e-4).all()
    assert ((d.taxon_kept_exact / d.taxon_mentions - d.taxon_rate_exact).abs() < 1e-4).all()


def test_all_pages_threshold_counts(per_system):
    d = per_system[(per_system.book == "Butler") & (per_system.pages_used == "all pages")]
    assert len(d) == 24 and set(d.primary_mentions) == {137} and set(d.taxon_mentions) == {43}
    p = d[d["passes_0.5%"]]
    assert len(p) == 4 and (p.primary_rate_exact < 0.90).sum() == 3 and (p.taxon_rate_exact < 0.90).sum() == 4
    adequate = d[d["keeps_90%_of_primary_exact"]]
    assert len(adequate) == 12 and (~adequate["passes_0.5%"]).sum() == 11
    assert (d.primary_kept_folded >= d.primary_kept_exact).all()      # folding never loses a mention


def test_page_subsets_are_complete():
    s = pd.read_csv(TABLES / "page_subsets.csv")
    n = s[s.threshold == 0.005].groupby(["book", "left_out"]).size()
    assert n.loc["Butler"].to_dict() == {0: 1, 1: 7, 2: 21, 3: 35}
    assert n.loc["Reeve"].to_dict() == {0: 1, 1: 9, 2: 36}
    assert not s.duplicated(["book", "subset", "threshold"]).any()
    b = s[(s.book == "Butler") & (s.threshold == 0.005) & (s.left_out > 0)]
    assert (b.passing.min(), b.passing.max(), int((b.passing == 0).sum())) == (0, 11, 23)
    # a statement about passing versions is not applicable where none passes
    assert b[b.passing == 0].K1.isna().all() and b[b.passing > 0].K1.notna().all()
    r = s[(s.book == "Reeve") & (s.threshold == 0.02) & (s.left_out > 0)]
    assert (r.K1f == True).sum() == 0 and len(r) == 45        # noqa: E712


def test_intervals_keep_four_decimals_and_exact_enumeration():
    iv = pd.read_csv(TABLES / "ocr_ladder_intervals.csv")
    assert set(iv.resamples) == {1716, 24310}                 # every multiset of 7 and of 9 pages
    assert (iv.resamples_used == iv.resamples).all()
    # values that round differently at two decimals when they are first rounded to three
    v = iv.set_index(["book", "statistic"]).loc[("Butler", "difference (preservation - (-CER))"), "ci_lo"]
    assert round(v, 4) == v and abs(v - round(v, 3)) > 0


def test_half_up_rounding():
    from claim_matrix import half_up
    assert half_up(0.4775, 3) == 0.478 and half_up(0.5535, 3) == 0.554 and half_up(53.488, 0) == 53.0
    assert half_up(-0.0009, 2) == 0.0


def test_uniform_error_reference():
    n = pd.read_csv(TABLES / "null_model_summary.csv")
    b = n[(n.book == "Butler") & (n.threshold.astype(str) == "0.005")].iloc[0]
    assert b.passing_under_90_observed == 3 and b.of_these_reference_expects_at_least_90 == 0
    s = pd.read_csv(TABLES / "null_model_survival.csv")
    assert ((s.expected > 0) & (s.expected <= 1)).all()
    assert (s[s.book == "Reeve"].observed_minus_expected > 0).all()


def test_claim_matrix_checks_pass():
    import claim_matrix
    failures, n = [], 0
    for c in claim_matrix.CLAIMS:
        for label, fn, expected, dec in c.get("checks", []):
            n += 1
            if abs(claim_matrix.half_up(fn(), dec) - expected) > 1e-9:
                failures.append((c["id"], label))
    assert not failures and n > 300
    assert claim_matrix.captions_covered()
    ids = [c["id"] for c in claim_matrix.CLAIMS]
    assert len(ids) == len(set(ids))
    committed = pd.read_csv(ROOT / "studies" / "proxy-validity-audit" / "CLAIM_EVIDENCE_MATRIX.csv")
    assert list(committed.claim_id) == ids
    # a numeric check is not a review: the two are recorded in separate columns
    assert {"verification_status", "full_claim_review"} <= set(committed.columns)
    # the column holds what the author stated about the claims, not an inference from the numeric check
    assert committed.full_claim_review.str.contains("the author stated on 2026-12-31").all()


def test_every_number_in_the_paper_is_accounted_for():
    import paper_numbers
    if not paper_numbers.TEX.exists():
        pytest.skip("not applicable: the source files of the submitted paper are not in this repository; "
                    "every reported number is checked against the committed files by test_claim_matrix_checks_pass")
    out, problems = paper_numbers.check()
    problems = [p for p in problems if "pdftotext not available" not in p]
    assert not problems, problems
    assert (out.status != "UNACCOUNTED").all() and len(out) > 250


def test_fixed_four_against_reselected_systems():
    """Removing pages changes the pages and the set of qualifying systems; the two are kept apart."""
    f = pd.read_csv(TABLES / "fixed_vs_reselected.csv")
    assert f.groupby("left_out").subset.nunique().to_dict() == {0: 1, 1: 7, 2: 21}
    a = f[f.subset == "all seven pages"].set_index("set")
    # on all pages the two sets are the same four versions
    assert a.loc["fixed four", "versions"] == a.loc["re-selected", "versions"] == 4
    assert a.loc["fixed four", "taxon_kept_exact"] == "23-33" and a.loc["fixed four", "taxon_mentions"] == 43
    b = f[f.subset == "without 8992643 8992644"].set_index("set")
    assert (b.loc["fixed four", "taxon_kept_exact"], b.loc["re-selected", "taxon_kept_exact"]) == ("18-21", "18-24")
    assert (b.loc["fixed four", "versions"], b.loc["re-selected", "versions"]) == (4, 8)
    # two denominators on the same rows: primary mentions and taxon-name mentions
    assert b.loc["fixed four", "primary_mentions"] == 89 and b.loc["fixed four", "taxon_mentions"] == 25
    assert b.loc["fixed four", "under_90_primary_exact"] == 0 and b.loc["fixed four", "under_90_taxon_exact"] == 4
    fixed = f[(f.set == "fixed four") & (f.left_out > 0)]
    assert len(fixed) == 28 and (fixed.under_90_taxon_exact == 4).all()


def test_names_and_mentions_are_counted_separately():
    n = pd.read_csv(TABLES / "name_level.csv")
    a = n[n.left_out == 0]
    assert len(a) == 4 and set(a.taxon_mentions) == {43} and set(a.distinct_names) == {29}
    assert (a.names_with_every_mention_kept <= a.names_with_some_mention_kept).all()
    assert (a.mentions_kept + a.mentions_lost == a.taxon_mentions).all()
    assert (a.lost_on_two_most_affected_names <= a.mentions_lost).all()
    # by distinct name each version keeps a larger share than by mention
    assert (a["names_every_%"] > a["mention_share_%"]).all()


def test_name_resolution_reads_saved_lookups():
    """The GBIF look-ups are saved; every pair of the table is in the saved file, so no network is needed."""
    import json
    r = pd.read_csv(TABLES / "name_resolution.csv")
    saved = {json.loads(line)["query"] for line in
             (ROOT / "studies" / "proxy-validity-audit" / "results" / "gbif_readings" / "gbif_responses.jsonl").read_text(encoding="utf-8").splitlines()}
    assert r.version_mention_pairs.sum() == 65
    assert len(saved) >= r.gold_string.nunique()
    lig = r[r.orthographic_class.str.startswith("2 ")]
    # where it can be tested, a ligature spelled out resolves to the same taxon
    assert set(lig[~lig.nomenclatural_verdict.str.startswith("not testable")].nomenclatural_verdict) == {"same taxon"}
    assert r[r.nomenclatural_verdict.str.startswith("not testable")].gold_key.isna().all()


def test_redrawn_figure_values_match_archived_records():
    """figures_check.py recomputes the values plotted in figures/paper_*.pdf from page counts, mention rows,
    the six-rule table, the locked metrics and the saved answers, and raises on any difference."""
    import runpy
    runpy.run_path(str(SCRIPTS / "figures_check.py"), run_name="__main__")
