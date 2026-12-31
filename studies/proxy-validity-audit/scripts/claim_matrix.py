"""Claim-to-evidence matrix of the paper, with every check that can be run from committed files.

Writes studies/proxy-validity-audit/CLAIM_EVIDENCE_MATRIX.csv: one row per quantitative claim of
the paper (abstract, body, figures, tables, discussion), with where the number comes from and how
far it was verified. A row whose numbers can be recomputed or read from a committed machine-readable
file carries checks; the script recomputes them, compares at the precision printed in the paper
(halves rounded up) and stops with an error on any mismatch. Rows without checks say why.

No model is called and nothing historical is re-run: the checks read saved tables, prediction
records and one training log.

    python studies/proxy-validity-audit/scripts/claim_matrix.py
"""
from __future__ import annotations

import csv
import gzip
import json
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from common_aims import ROOT, STUDY, TABLES

OUT = STUDY / "CLAIM_EVIDENCE_MATRIX.csv"
REPRO = "bash studies/proxy-validity-audit/reproduce.sh"
SELF = "python studies/proxy-validity-audit/scripts/claim_matrix.py"
NOT_RERUN = "not re-run (saved outputs of a paid or GPU run); the check reads the committed file"
T = "studies/proxy-validity-audit/tables/"
S = "studies/proxy-validity-audit/scripts/"

PRE = "pre-registered"
LCK = "locked test"
EXP = "exploratory, new in this paper"
EXP_OLD = "exploratory, reported before this paper"
F_MAIN = "FREEZE.json"
F_BENCAO = "data/bencao/FREEZE_bencao.json; docs/notes/bencao_prereg.md"
F_RL = "rl/training/configs/TEST_PROTOCOL.md"
F_NONE = "none (logged in DEVIATIONS.md, {})"

RECOMPUTED = "recomputed by script from committed files: match"
READ = "read by script from a committed table: match"
ARTIFACT = "verified from committed artifacts (not checked by script)"


def csv_(path):
    return pd.read_csv(ROOT / path)


def half_up(v, dec):
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))


def row(df, **kw):
    for k, v in kw.items():
        df = df[df[k] == v]
    if len(df) != 1:
        raise SystemExit(f"expected one row for {kw}, found {len(df)}")
    return df.iloc[0]


# ---------------------------------------------------------------- values used by several claims
def ladder():
    iv = csv_(T + "ocr_ladder_intervals.csv").set_index(["book", "statistic"])
    return iv


def cross(book, strategy, primary="legacy"):
    return row(csv_(T + "cross_representation.csv"), primary_text=primary, book=book, strategy=strategy)


def thr(book, t):
    return row(csv_(T + "cer_threshold_audit.csv"), book=book, cer_threshold=t)


def surv_minus_recall(book):
    d = csv_("results/ocr_ladder/downstream.csv")
    d = d[(d.ocr != "expert") & (d.book == book)]
    g = d.preserved - d.value_R
    return [g.median(), g.min(), g.max()]


def butler_taxa():
    g = csv_("gold/gold_mentions_gloria_test.csv")
    sp = csv_("data/sample_split.csv").rename(columns={"PageID": "page_id"})
    g = g.merge(sp[["page_id", "book"]], on="page_id")
    g = g[(g.book == "Butler") & (g.field == "taxon") & (g.adjudication != "excluded")]
    return [len(g), g.text.str.strip().str.lower().nunique()]


def headings():
    """Butler taxon-name mentions that are capitalised headings with a ligature: mentions, distinct
    strings, and version-by-mention pairs lost on them by the four versions under 0.5% CER."""
    m = csv_("results/ocr_ladder/mentions.csv").query("split == 'test' and book == 'Butler' and field == 'taxon'")
    h = m.gold_text.str.fullmatch("[A-ZÆŒ]+") & m.gold_text.str.contains("[ÆŒ]")
    one = m[(m.ocr == "legacy (BHL)") & h]
    lost = m[h & m.ocr.isin(["ovis-ocr2", "qianfan-ocr", "unlimited-ocr", "unlimited-ocr2"]) & ~m.preserved]
    return [len(one), one.gold_text.nunique(), len(lost)]


def paired(x, y):
    return row(csv_("rl/training/results_test/paired_p0_test_inbook.csv"), x=x, y=y, metric="repair_rate", scored="raw")


def copies(seed):
    p = ROOT / f"rl/training/runs/20261121-1832_p0s{seed}/grpo_s{seed}_completions.jsonl.gz"
    n = k = 0
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if 250 <= r["step"] <= 299:
                n += 1
                k += bool(r["copy"])
    return [k, n, k / n]


def rl(st, model, col):
    return row(csv_("rl/training/results_test/metrics.csv"), set=st, model=model)[col]


def k90_track3():
    d = csv_("results/goal_oriented_review/track3_butler_linking_fanout.csv")
    target = d.goal_directed.iloc[0] + 0.9 * (d.goal_directed.iloc[-1] - d.goal_directed.iloc[0])
    return [int(d[d.goal_directed >= target].reviews.min()), int(d[d.error_risk >= target].reviews.min()),
            int(d.total_distinct_queries.iloc[0])]


def level3(book, route):
    return row(csv_("results/level3_anchor/test_controlled_boxes.csv"), subset="all", book=book, route=route)


def scores(book, version, col="value_F1"):
    return row(csv_("results/analysis_test_main/scores.csv"), model="claude-opus-5-5", condition="G1",
               field="ALL_PRIMARY", book=book, version=version)[col]


def comp(name):
    return row(csv_("results/analysis_test_main/comparisons.csv"), rq="RQ1", book="Reeve", field="ALL_PRIMARY",
               comparison=name, preregistered=True)


def rq4(book):
    return row(csv_("results/analysis_test_main/rq4_summary.csv"), book=book, version="legacy")


def agree(field):
    return row(csv_("results/agreement_independent/agreement.csv"), book="ALL_BOOKS", field=field)


def link():
    return row(csv_("results/linking_test/summary.csv"), run="20261119-2052_claude-opus-5-5_test_batch", version="expert",
               condition="G1", linker="expanded")


def budget(book):
    return row(csv_(T + "matched_review_budget.csv"), book=book, budget=30)


def rb(book, target):
    return row(csv_(T + "review_baselines.csv"), book=book, target=target)


V0, V1, V2 = "V0_frozen_gold", "V1_without_discussed_row", "V2_without_two_discussed_pages"
ACC = "acceptance rules, legacy OCR"


def sens(analysis, item, measure):
    return row(csv_(T + "sensitivity_assisted_label.csv"), analysis=analysis, item=item, measure=measure)


def inbook_books():
    c = {}
    for line in open(ROOT / "rl/training/data/p0_test_inbook.jsonl", encoding="utf-8"):
        b = json.loads(line)["book"]
        c[b] = c.get(b, 0) + 1
    return c


def diff(book, a, b, primary="legacy"):
    d = csv_(T + "cross_representation_differences.csv")
    return row(d, primary_text=primary, book=book, **{"from": a, "to": b})


def rc(book, check, item):
    """One value of tables/reviewer_checks.csv, found by the start of its check and a part of its item."""
    d = csv_(T + "reviewer_checks.csv")
    d = d[(d.book == book) & d.check.str.startswith(check) & d.item.str.contains(item, regex=False)]
    if len(d) != 1:
        raise SystemExit(f"expected one reviewer check for {book} / {check} / {item}, found {len(d)}")
    return d.iloc[0]


def pair(v, k):
    """k-th integer in a value such as '11 of 12; 12 of 15' or '4; 0'."""
    import re
    return int(re.findall(r"\d+", str(v))[k])


def sub(book, t, left_out=None):
    d = csv_(T + "page_subsets.csv")
    d = d[(d.book == book) & (d.threshold == t)]
    return d[d.left_out == 0].iloc[0] if left_out is None else d[d.left_out > 0]


def nm(book, t):
    d = csv_(T + "null_model_summary.csv")
    return d[(d.book == book) & (d.threshold.astype(str) == str(t))].iloc[0]


def ns(book):
    return csv_(T + "null_model_survival.csv").query("book == @book")


def fx(subset, which):
    return row(csv_(T + "fixed_vs_reselected.csv"), subset=subset, set=which)


def fxs():
    d = csv_(T + "fixed_vs_reselected.csv")
    return d[(d.set == "fixed four") & (d.left_out > 0)]


def nl():
    return csv_(T + "name_level.csv").query("left_out == 0")


def nr(verdict):
    d = csv_(T + "name_resolution.csv")
    return int(d[d.nomenclatural_verdict.str.startswith(verdict)].version_mention_pairs.sum())


def classes(book, klass, col="version_mention_pairs"):
    d = csv_(T + "taxon_loss_classes.csv")
    return d[(d.book == book) & (d.scope == "versions passing the headline threshold") & d["class"].str.startswith(klass)].iloc[0][col]


C, P = "taxon checklist", "page taxon x locality pairs"
ANCHOR, VISION = "R4c_opusG1_dots_hocr_anchor", "R1_opus_V3_image"

# ---------------------------------------------------------------- the claims
# checks: list of (label, function returning a number, value printed in the paper, decimals printed)
EXP_REV = "exploratory, new in this paper (suggested by an independent review of the draft)"
D23 = F_NONE.format("2026-12-23")
FOUR = ["ovis-ocr2", "qianfan-ocr", "unlimited-ocr", "unlimited-ocr2"]


def four(col, f):
    d = ns("Butler")
    return getattr(d[d.ocr.isin(FOUR)][col], f)()


CLAIMS = [
    dict(id="T01", sec="2 Testbed", fig="", claim="Size of the labelled set: mentions labelled by the author, and primary mentions on the test pages.",
         reported="607 mentions on 22 pages; 16 test pages: 137 primary mentions in Butler (7 pages), 213 in Reeve (9 pages)",
         num="607 = 186 dev + 421 test rows (2 test rows with adjudication 'excluded' are dropped from 423)", den="22 pages = 6 dev + 16 test",
         data="Butler 1907 and Reeve 1849, dev and test pages", tier=PRE, freeze=F_MAIN,
         src="gold/gold_mentions_gloria.csv; gold/gold_mentions_gloria_test.csv; data/sample_split.csv; results/analysis_test_main/scores.csv",
         script="src/check_gold.py; src/analyze.py", out="results/analysis_test_main/scores.csv", cmd=SELF,
         limits="Counts are mentions, not unique names. One main labeller. The six dev pages are not blind to model output. Earlier model outputs on the test pages existed but stayed sealed while the test pages were labelled.",
         checks=[("dev+test rows", lambda: len(csv_("gold/gold_mentions_gloria.csv")) + (csv_("gold/gold_mentions_gloria_test.csv").adjudication != "excluded").sum(), 607, 0),
                 ("Butler primary", lambda: scores("Butler", "expert", "gold"), 137, 0), ("Reeve primary", lambda: scores("Reeve", "expert", "gold"), 213, 0),
                 ("Butler pages", lambda: scores("Butler", "expert", "pages"), 7, 0), ("Reeve pages", lambda: scores("Reeve", "expert", "pages"), 9, 0)]),
    dict(id="T02", sec="2 Testbed; 6 Discussion", fig="", claim="Agreement with a second labeller on five test pages.",
         reported="0.90 exact spans, 0.95 overlap, 0.75 locality spans (the 5 pages together)",
         num="2 x matched spans: 141 exact, 149 overlapping; locality 23 exact", den="spans of both labellers: 158 + 156; locality 30 + 31",
         data="5 test pages (2 Butler, 3 Reeve), counted together", tier=PRE, freeze=F_MAIN,
         src="results/agreement_independent/agreement.csv; gold/gold_mentions_friend.csv", script="src/agreement.py",
         out="results/agreement_independent/agreement.csv", cmd=SELF,
         limits="The only figure in the paper that is counted across both books. Per book, locality exact agreement is 0.96 (Butler) and 0.59 (Reeve). The second labeller was instructed to work without an AI assistant; compliance is not recorded, so the paper says 'separately', not 'independently'.",
         checks=[("exact", lambda: agree("ALL_PRIMARY").agreement_exact, 0.90, 2), ("overlap", lambda: agree("ALL_PRIMARY").agreement_overlap, 0.95, 2),
                 ("locality", lambda: agree("locality").agreement_exact, 0.75, 2), ("pages", lambda: agree("ALL_PRIMARY").pages, 5, 0)]),
    dict(id="M01", sec="3 Describing", fig="", claim="Baseline extraction value F1 of the frozen condition (Claude Opus 5.5, G1) on three text versions.",
         reported="legacy 0.60 / 0.64; modern 0.95 / 0.98; expert 0.98 / 0.98 (Butler / Reeve)",
         num="value-level true positives (not stored; P, R and F1 are)", den="137 / 213 gold mentions; predictions e.g. 131 / 213 on legacy",
         data="16 test pages, per book", tier=PRE, freeze=F_MAIN, src="results/analysis_test_main/scores.csv; results/20261119-2052_claude-opus-5-5_test_batch/",
         script="src/analyze.py; src/score.py", out="results/analysis_test_main/scores.csv", cmd=NOT_RERUN,
         limits="Only Reeve is the pre-registered book for the deltas; Butler comparisons are descriptive.",
         checks=[(f"{b} {v}", (lambda b=b, v=v: scores(b, v)), e, 2) for b, v, e in
                 [("Butler", "legacy", 0.60), ("Reeve", "legacy", 0.64), ("Butler", "modern_dots-mocr", 0.95), ("Reeve", "modern_dots-mocr", 0.98),
                  ("Butler", "expert", 0.98), ("Reeve", "expert", 0.98)]]),
    dict(id="M02", sec="3 Describing", fig="", claim="Pre-registered gains in Reeve between text versions, against thresholds set in advance.",
         reported="legacy to modern +0.34 [0.25, 0.46]; modern to expert +0.005 [-0.015, 0.03]",
         num="difference of value F1", den="9 Reeve test pages (page bootstrap)", data="Reeve test pages", tier=PRE, freeze=F_MAIN,
         src="results/analysis_test_main/comparisons.csv; PREREGISTRATION.md (thresholds: at least 0.10; less than 0.05)", script="src/analyze.py",
         out="results/analysis_test_main/comparisons.csv", cmd=NOT_RERUN, limits="Nine pages; a 1,000-draw page bootstrap from the frozen analysis, not the exact enumeration used for the new analyses.",
         checks=[("gain", lambda: comp("modern OCR vs legacy OCR")["diff"], 0.34, 2), ("lo", lambda: comp("modern OCR vs legacy OCR")["lo"], 0.25, 2),
                 ("hi", lambda: comp("modern OCR vs legacy OCR")["hi"], 0.46, 2), ("gain2", lambda: comp("expert vs modern OCR")["diff"], 0.005, 3),
                 ("lo2", lambda: comp("expert vs modern OCR")["lo"], -0.015, 3), ("hi2", lambda: comp("expert vs modern OCR")["hi"], 0.03, 2)]),
    dict(id="M03", sec="Abstract; 3 Describing", fig="Figure 3", claim="Number of OCR versions of the test pages run through the frozen extraction condition.",
         reported="24 per book (22 public leaderboard outputs, one commercial OCR, the legacy OCR)", num="24", den="",
         data="16 test pages", tier=EXP_OLD, freeze=F_NONE.format("2026-11-20"), src="results/ocr_ladder/downstream.csv; results/ocr_ladder/ocr_models.csv",
         script="src/ocr_ladder.py; src/ocr_ladder_downstream.py", out=T + "ocr_ladder_per_page.csv", cmd=REPRO,
         limits="The 24 versions share the same pages, so they are not independent observations. They are heterogeneous (Markdown-emitting models, a line recogniser, Tesseract, legacy OCR). Three further leaderboard rows were not run through extraction and are not used.",
         checks=[("versions", lambda: csv_(T + "ocr_ladder_per_page.csv").groupby("book").ocr.nunique().min(), 24, 0),
                 ("versions max", lambda: csv_(T + "ocr_ladder_per_page.csv").groupby("book").ocr.nunique().max(), 24, 0)]),
    dict(id="M04", sec="Abstract; 3 Describing", fig="Figure 3; Table 3", claim="Rank correlation of extraction F1 with page CER across OCR versions (compass reading), and how it depends on the aggregation of page CERs.",
         reported="median page CER: Butler -0.11 [-0.58, 0.04]; Reeve -0.61 [-0.69, 0.00]; with the mean of page CERs -0.35 and -0.46",
         num="Spearman rho over 24 versions", den="exact enumeration of page resamples: 1,716 multisets of 7 pages, 24,310 of 9",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22 and 2026-12-23"),
         src="results/ocr_ladder/*.csv; results/review_signals/predictions.csv", script=S + "ocr_ladder_intervals.py; " + S + "reviewer_checks.py",
         out=T + "ocr_ladder_intervals.csv; " + T + "reviewer_checks.csv", cmd=REPRO,
         limits="The ranges are page-resampling ranges, not calibrated intervals: 7 and 9 pages, with most mentions on a few of them. The Butler range includes zero; the Reeve range ends at zero (0.0009 before rounding, 2.5% of the resampling mass at or below zero). An earlier draft printed [-0.69, 0.04] and then [-0.68, 0.03] from 2,000 random draws; exact enumeration replaced them on 2026-12-23. With the mention-weighted mean the correlations are -0.40 and -0.67.",
         checks=[(f"{b} {c}", (lambda b=b, c=c, s=s: s * ladder().loc[(b, "rho(F1, -page CER)"), c]), e, 2) for b, c, s, e in
                 [("Butler", "point", -1, -0.11), ("Butler", "ci_hi", -1, -0.58), ("Butler", "ci_lo", -1, 0.04),
                  ("Reeve", "point", -1, -0.61), ("Reeve", "ci_hi", -1, -0.69), ("Reeve", "ci_lo", -1, 0.00)]] +
                [("B mean", lambda: rc("Butler", "a ", "rho(F1, page CER), mean").value, -0.35, 2), ("R mean", lambda: rc("Reeve", "a ", "rho(F1, page CER), mean").value, -0.46, 2)]),
    dict(id="M05", sec="3 Describing", fig="Figure 3; Table 3", claim="Rank correlation of extraction F1 with exact mention survival.",
         reported="Butler 0.96; Reeve 1.00 (Figure 1: ranges [0.83, 0.98] and [0.98, 1.00])", num="Spearman rho over 24 versions", den="exact enumeration of page resamples",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22 and 2026-12-23"), src="results/ocr_ladder/*.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "ocr_ladder_intervals.csv", cmd=REPRO,
         limits="Largely by construction: value F1 and exact survival share the gold labels, the exact-character rule and verbatim slicing. With ligatures folded the correlation is 0.90 and 0.86.",
         checks=[(f"{b} {c}", (lambda b=b, c=c: ladder().loc[(b, "rho(F1, preservation)"), c]), e, 2) for b, c, e in
                 [("Butler", "point", 0.96), ("Butler", "ci_lo", 0.83), ("Butler", "ci_hi", 0.98), ("Reeve", "point", 1.00), ("Reeve", "ci_lo", 0.98), ("Reeve", "ci_hi", 1.00)]]),
    dict(id="M06", sec="3 Describing", fig="", claim="Paired difference between the two rank correlations, positive in every page resample, and its range when each test page is dropped in turn.",
         reported="Butler 0.84 [0.36, 0.97], leave-one-out 0.59 to 0.87; Reeve 0.38 [0.30, 1.00], leave-one-out 0.40 to 0.55",
         num="rho(F1, survival) - rho(F1, -CER)", den="exact enumeration of page resamples; 7 / 9 leave-one-out fits", data="test pages, per book", tier=EXP,
         freeze=F_NONE.format("2026-12-22 and 2026-12-23"), src="results/ocr_ladder/*.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "ocr_ladder_intervals.csv; " + T + "ocr_ladder_leave_one_page_out.csv", cmd=REPRO,
         limits="Partly definitional (see M05). In Reeve the full-sample value 0.38 lies below all nine leave-one-out values, a sign of how unstable rank statistics are at this size. Leave-one-out was suggested by an outside review.",
         checks=[("B diff", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "point"], 0.84, 2),
                 ("B lo", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "ci_lo"], 0.36, 2),
                 ("B hi", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "ci_hi"], 0.97, 2),
                 ("R diff", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "point"], 0.38, 2),
                 ("R lo", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "ci_lo"], 0.30, 2),
                 ("R hi", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "ci_hi"], 1.00, 2),
                 ("B never <= 0", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "share_at_or_below_zero"], 0, 4),
                 ("R never <= 0", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "share_at_or_below_zero"], 0, 4)] +
                [(f"{b} lopo {f}", (lambda b=b, f=f: getattr(csv_(T + "ocr_ladder_leave_one_page_out.csv").query("book == @b").difference, f)()), e, 2)
                 for b, f, e in [("Butler", "min", 0.59), ("Butler", "max", 0.87), ("Reeve", "min", 0.40), ("Reeve", "max", 0.55)]]),
    dict(id="M07", sec="Abstract; 3 Describing; Table 3", fig="Table 1; Figure 3 (dashed lines); Figure 1 (panel A)", claim="A 0.5% CER threshold errs both ways in Butler.",
         reported="4 pass; 3 of the 4 keep under 90% of primary mentions; 11 of the 12 versions that keep 90% are rejected",
         num="3 passing versions under 90%; 11 adequate versions rejected", den="4 passing versions; 12 versions that keep 90%; 137 primary gold mentions", data="Butler, 7 test pages, 24 OCR versions",
         tier=EXP, freeze=F_NONE.format("2026-12-22"), src="results/ocr_ladder/pages.csv; results/ocr_ladder/mentions.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "cer_threshold_audit.csv", cmd=REPRO,
         limits="The 90% target is on PRIMARY mentions (137, all five fields); the taxon-name counts of N04 have another denominator. 0.5% was named as the Butler headline threshold in the page-sensitivity plan (DEVIATIONS.md 2026-12-23) before the subset results; a draft that led with 2% instead was withdrawn. Thresholds and the 90% target were chosen after outputs had been seen. The 90% line is crossed by a few mentions (117 to 119 kept against 124 needed). 'Four pass' is a property of the median over seven pages: see N02.",
         checks=[("pass", lambda: thr("Butler", 0.005).passing, 4, 0), ("under 90", lambda: thr("Butler", 0.005).passing_below_90, 3, 0),
                 ("rejected", lambda: thr("Butler", 0.005).meeting_90_rejected, 11, 0), ("adequate", lambda: thr("Butler", 0.005).meeting_90_total, 12, 0),
                 ("0.25% none", lambda: thr("Butler", 0.0025).passing + thr("Reeve", 0.0025).passing, 0, 0)]),
    dict(id="M09", sec="3 Describing", fig="Table 1", claim="The threshold audit table: passing versions, those under 90% (exact and with ligatures folded), the uniform-error reference, taxon names, mentions without a ligature, and adequate versions rejected.",
         reported="Butler <0.5%: 4; 3 (1); 3; 4 (4); 0; 11 of 12 (12 of 15). <1%: 10; 5 (3); 8; 8 (8); 0; 7 of 12 (8 of 15). <2%: 18; 7 (5); 16; 11 (11); 2; 1 of 12 (2 of 15). Reeve <1%: 0; 13 of 13 (18 of 18). <2%: 12; 4 (0); 12; 0 (0); 0; 5 of 13 (6 of 18). Denominators 137, 213, 43, 74; 18 and 17 mentions with a ligature; none under 1% in Reeve although 13 keep 90%",
         num="see reported value", den="24 versions per book; primary mentions 137 / 213; taxon-name mentions 43 / 74 (a different denominator)", data="all test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22 and 2026-12-23"),
         src="results/ocr_ladder/pages.csv; results/ocr_ladder/mentions.csv", script=S + "page_sensitivity.py; " + S + "null_model.py; " + S + "reviewer_checks.py",
         out=T + "page_subsets.csv; " + T + "threshold_per_system.csv; " + T + "null_model_summary.csv; " + T + "reviewer_checks.csv", cmd=REPRO,
         limits="Two denominators in one table: 'all mentions' are primary gold mentions, 'taxon names' are taxon-name mentions. Reading a taxon count against the 90% of all mentions produced an apparent contradiction in an earlier report; the per-system table and a regression test now keep them apart. The taxon and no-ligature columns are descriptive additions, not part of the rule logged on 2026-12-22.",
         checks=[(f"{b} {t} {c}", (lambda b=b, t=t, c=c: sub(b, t)[c]), e, 0) for b, t, vals in
                 [("Butler", 0.005, dict(passing=4, passing_under_90_primary=3, passing_under_90_primary_folded=1, passing_under_90_taxon=4, passing_under_90_taxon_folded=4, adequate_rejected=11, adequate_primary=12, primary_mentions=137, taxon_mentions=43)),
                  ("Butler", 0.01, dict(passing=10, passing_under_90_primary=5, passing_under_90_primary_folded=3, passing_under_90_taxon=8, passing_under_90_taxon_folded=8, adequate_rejected=7)),
                  ("Butler", 0.02, dict(passing=18, passing_under_90_primary=7, passing_under_90_primary_folded=5, passing_under_90_taxon=11, passing_under_90_taxon_folded=11, adequate_rejected=1)),
                  ("Reeve", 0.01, dict(passing=0, adequate_rejected=13, adequate_primary=13)),
                  ("Reeve", 0.02, dict(passing=12, passing_under_90_primary=4, passing_under_90_primary_folded=0, passing_under_90_taxon=0, passing_under_90_taxon_folded=0, adequate_rejected=5, primary_mentions=213, taxon_mentions=74))]
                 for c, e in vals.items()] +
                [(f"ref {b} {t}", (lambda b=b, t=t: nm(b, t).passing_reference_under_90), e, 0) for b, t, e in [("Butler", 0.005, 3), ("Butler", 0.01, 8), ("Butler", 0.02, 16), ("Reeve", 0.02, 12)]] +
                [(f"nolig {b} {t}", (lambda b=b, t=t: pair(rc(b, "b ", f"median under {t}%: passing").value, 1)), e, 0) for b, t, e in [("Butler", "0.5", 0), ("Butler", "1", 0), ("Butler", "2", 2), ("Reeve", "2", 0)]] +
                [(f"folded rej {b} {t} {k}", (lambda b=b, t=t, k=k: pair(rc(b, "d ", f"median under {t}%").value, k)), e, 0) for b, t, vals in
                 [("Butler", "0.5", [11, 12, 12, 15]), ("Butler", "1", [7, 12, 8, 15]), ("Butler", "2", [1, 12, 2, 15]), ("Reeve", "1", [13, 13, 18, 18]), ("Reeve", "2", [5, 13, 6, 18])]
                 for k, e in enumerate(vals)] +
                [("B lig", lambda: pair(rc("Butler", "b ", "by field").value, 0), 18, 0),
                 ("R lig", lambda: sum(pair(rc("Reeve", "b ", "by field").value, k) for k in range(3)), 17, 0)]),
    dict(id="M10", sec="3 Describing", fig="", claim="Extraction adds almost no loss beyond OCR: gap between mention survival and value recall across OCR versions.",
         reported="survival minus recall: median 0.025 in Butler, 0.010 in Reeve",
         num="share of gold mentions intact minus value recall, per OCR version", den="24 versions per book", data="test pages, per book", tier=EXP_OLD,
         freeze=F_NONE.format("2026-11-20"), src="results/ocr_ladder/downstream.csv", script="src/ocr_ladder_downstream.py", out="results/ocr_ladder/downstream.csv", cmd=SELF,
         limits="Ranges -0.007 to 0.044 and -0.005 to 0.019. An earlier draft printed this as 'recall minus survival, median +0.014', with the sign reversed and both books together.",
         checks=[("B med", lambda: surv_minus_recall("Butler")[0], 0.025, 3), ("R med", lambda: surv_minus_recall("Reeve")[0], 0.010, 3)]),
    dict(id="N01", sec="Abstract; 3 Describing; Table 3", fig="Table 1 (text beside it)", claim="A uniform-error reference reproduces the shortfall on all mentions; taxon-name mentions fall below it and rejected adequate versions sit above it.",
         reported="mean mention length 11 characters; at a uniform 0.5% an 11-character string survives with probability 0.95; the four Butler versions under 0.5%: reference 0.86 to 0.92, observed 0.85 to 0.92; taxon-name mentions 13 to 29 points below the reference; the 11 rejected versions that keep 90% are 2 to 24 points above it",
         num="mean over mentions of (1 - page CER)^length, against the observed share intact", den="137 primary and 43 taxon-name mentions per version", data="Butler, 7 test pages", tier=EXP_REV,
         freeze=D23, src=T + "ocr_ladder_per_page.csv; results/ocr_ladder/mentions.csv", script=S + "null_model.py", out=T + "null_model_survival.csv; " + T + "null_model_summary.csv", cmd=REPRO,
         limits="A description, not a fitted model: errors are not independent, CER counts insertions, and CER is computed on case-folded page text. It supports one statement only, for the four Butler versions under 0.5%: their shortfall on all mentions is no more than the page CERs and the mention lengths imply. The median CER is not what implies it (0.995^11 = 0.95): the reference uses every page, and the median hides the worst ones. At 1% and 2% the reference expects more shortfalls than occur (8 and 16 against 5 and 7), so it is not a general account. In Reeve every version is above the reference. An earlier draft attributed the failure to string length alone; a second-round review corrected that.",
         checks=[("length", lambda: ns("Butler").mean_length.iloc[0], 11, 0), ("uniform", lambda: 0.995 ** 11, 0.95, 2), ("exp min", lambda: four("expected", "min"), 0.86, 2), ("exp max", lambda: four("expected", "max"), 0.92, 2),
                 ("obs min", lambda: four("observed", "min"), 0.85, 2), ("obs max", lambda: four("observed", "max"), 0.92, 2),
                 ("taxon gap small", lambda: -100 * four("taxon_observed_minus_expected", "max"), 13, 0), ("taxon gap large", lambda: -100 * four("taxon_observed_minus_expected", "min"), 29, 0),
                 ("rejected adequate", lambda: len(ns("Butler").query("median_page_cer >= 0.005 and observed >= 0.9")), 11, 0),
                 ("above min", lambda: 100 * ns("Butler").query("median_page_cer >= 0.005 and observed >= 0.9").observed_minus_expected.min(), 2, 0),
                 ("above max", lambda: 100 * ns("Butler").query("median_page_cer >= 0.005 and observed >= 0.9").observed_minus_expected.max(), 24, 0),
                 ("none beyond reference", lambda: nm("Butler", 0.005).of_these_reference_expects_at_least_90, 0, 0),
                 ("Reeve all above", lambda: int((ns("Reeve").observed_minus_expected > 0).all()), 1, 0)]),
    dict(id="N02", sec="Abstract; 3 Describing; Table 3", fig="Table 2", claim="The set of versions passing 0.5% depends on the pages sampled and on the aggregation; the false rejections are stable.",
         reported="63 overlapping subsets leaving out one, two or three of the seven Butler pages; versions under 0.5% range from none to eleven; none passes in 23; with the mean of page CERs no version is under 0.5% (lowest 0.76%); at least half of the adequate versions rejected in 62 of the 63, among them all 28 that leave out one or two pages",
         num="subsets in which the statement holds", den="63 subsets = 7 + 21 + 35 (overlapping, not independent)", data="Butler test pages, 24 OCR versions", tier=EXP, freeze=D23,
         src=T + "ocr_ladder_per_page.csv; results/ocr_ladder/mentions.csv", script=S + "page_sensitivity.py; " + S + "reviewer_checks.py", out=T + "page_subsets.csv; " + T + "page_subsets_summary.csv", cmd=REPRO,
         limits="Counts over overlapping subsets are descriptions of sensitivity, not replications and not a significance statement. Where a passing version exists, one under 90% of primary mentions is found in 25 of 40 subsets (exact) and one under 90% of taxon-name mentions in 38 of 40. Pages 8992643, 8992644 and 8992647 carry the ligatured headings and have similar influence; the two pages discussed with an AI assistant are not special among them.",
         checks=[("subsets", lambda: len(sub("Butler", 0.005, 1)), 63, 0), ("min pass", lambda: sub("Butler", 0.005, 1).passing.min(), 0, 0), ("max pass", lambda: sub("Butler", 0.005, 1).passing.max(), 11, 0),
                 ("none pass", lambda: (sub("Butler", 0.005, 1).passing == 0).sum(), 23, 0), ("K3", lambda: (sub("Butler", 0.005, 1).K3 == True).sum(), 62, 0), ("K3 in one- and two-page subsets", lambda: (sub("Butler", 0.005, 1).query("left_out <= 2").K3 == True).sum(), 28, 0),
                 ("lowest mean", lambda: rc("Butler", "a ", "lowest mean page CER").value, 0.76, 2), ("mean none", lambda: pair(rc("Butler", "a ", "mean under 0.5%").value, 0), 0, 0)]),
    dict(id="N03", sec="Abstract; 3 Describing", fig="Table 2 (ligatures spelled out)", claim="With the two ligatures spelled out, Reeve's shortfall at 2% disappears in all pages and in every page subset.",
         reported="4 passing versions under 90% become 0; 45 page subsets; it is Linnæus read as Linnaeus", num="passing versions under 90% of primary mentions with ligatures folded: 0", den="12 passing versions; 45 subsets = 9 + 36",
         data="Reeve test pages", tier=EXP, freeze=D23, src="results/ocr_ladder/mentions.csv (column preserved_folded, in the table since 2026-11-20)", script=S + "page_sensitivity.py; " + S + "reviewer_checks.py",
         out=T + "page_subsets.csv; " + T + "reviewer_checks.csv", cmd=REPRO,
         limits="Reeve has 17 mentions printed with a ligature: Linnæus 12 times, Linnæan in an institution 4 times, and one taxon name. The nomenclatural argument for folding applies to taxon names only; whether 'Linnaeus' for 'Linnæus' is a loss is a question about person names, not settled by the zoological code.",
         checks=[("all pages", lambda: sub("Reeve", 0.02).passing_under_90_primary_folded, 0, 0), ("subsets", lambda: len(sub("Reeve", 0.02, 1)), 45, 0),
                 ("folded holds", lambda: (sub("Reeve", 0.02, 1).K1f == True).sum(), 0, 0), ("exact", lambda: sub("Reeve", 0.02).passing_under_90_primary, 4, 0)]),
    dict(id="N04", sec="Abstract; 3 Describing", fig="Figure 4; Table 2; Figure 1 (panel A)", claim="Taxon-name mentions kept by the four Butler versions under 0.5%: a subset with its own denominator; the effect of pages separated from the effect of which systems qualify.",
         reported="23 to 33 of 43 taxon-name mentions (53-77%); without the two pages richest in ligatured headings the same four keep 18 to 21 of 25 (72-84%), and the eight versions then under the threshold keep 18 to 24 (72-96%); no other removal lifts the four's minimum as far: over the 28 overlapping subsets that leave out one or two pages they keep 37-85%, always under 90%, and all four pass the threshold in 18 subsets, none in the other 10; three Butler test pages within five leaves hold 26 of the 43 taxon-name mentions",
         num="taxon-name mentions intact on exact characters, lowest to highest version", den="TAXON-NAME mentions only: 43 on seven pages, 25 on five. Not the 137 / 89 primary mentions on which the 90% target of the audit is defined",
         data="Butler test pages; the 4 versions under 0.5% median page CER on all seven pages, held fixed, beside the versions under 0.5% on each subset", tier=EXP, freeze=F_NONE.format("2026-12-23 and 2026-12-24"),
         src="results/ocr_ladder/mentions.csv; results/ocr_ladder/pages.csv", script=S + "fixed_systems.py; " + S + "page_sensitivity.py", out=T + "fixed_vs_reselected.csv; " + T + "threshold_per_system.csv", cmd=REPRO,
         limits="TWO DENOMINATORS, never to be read against each other: the 90% target of the threshold audit is on primary mentions of all five fields; this row counts taxon-name mentions only, and reading '90% of taxon names' is a descriptive addition. Removing pages changes the pages and the set of qualifying systems; the two are reported separately. With ligatures folded the four are under 90% of taxon-name mentions in 27 of the 28 subsets. Subsets overlap and are not independent. The two pages removed (8992643, 8992644) are the two the author discussed with an AI assistant (row S02) and are consecutive leaves; their removal is the one most favourable to the four by their minimum, and is reported as such.",
         checks=[("range", lambda: int(fx("all seven pages", "fixed four").taxon_kept_exact == "23-33"), 1, 0), ("den", lambda: fx("all seven pages", "fixed four").taxon_mentions, 43, 0),
                 ("pct", lambda: int(fx("all seven pages", "fixed four")["taxon_kept_exact_%"] == "53-77"), 1, 0), ("low", lambda: 100 * 23 / 43, 53, 0), ("high", lambda: 100 * 33 / 43, 77, 0),
                 ("five pages fixed", lambda: int(fx("without 8992643 8992644", "fixed four").taxon_kept_exact == "18-21"), 1, 0), ("den5", lambda: fx("without 8992643 8992644", "fixed four").taxon_mentions, 25, 0),
                 ("fixed pct", lambda: int(fx("without 8992643 8992644", "fixed four")["taxon_kept_exact_%"] == "72-84"), 1, 0),
                 ("five pages reselected", lambda: int(fx("without 8992643 8992644", "re-selected").taxon_kept_exact == "18-24"), 1, 0),
                 ("reselected n", lambda: fx("without 8992643 8992644", "re-selected").versions, 8, 0), ("reselected pct", lambda: int(fx("without 8992643 8992644", "re-selected")["taxon_kept_exact_%"] == "72-96"), 1, 0),
                 ("subsets", lambda: len(fxs()), 28, 0), ("all four under 90 taxon", lambda: (fxs().under_90_taxon_exact == 4).sum(), 28, 0),
                 ("folded", lambda: (fxs().under_90_taxon_folded == 4).sum(), 27, 0),
                 ("range low", lambda: fxs()["taxon_kept_exact_%"].str.split("-").str[0].astype(int).min(), 37, 0),
                 ("range high", lambda: fxs()["taxon_kept_exact_%"].str.split("-").str[1].astype(int).max(), 85, 0),
                 ("best minimum is that pair", lambda: int(fxs().assign(lo=fxs()["taxon_kept_exact_%"].str.split("-").str[0].astype(int)).sort_values("lo").iloc[-1].subset == "without 8992643 8992644"), 1, 0),
                 ("all four pass", lambda: (fxs().of_the_fixed_four_still_passing == 4).sum(), 18, 0), ("none passes", lambda: (fxs().of_the_fixed_four_still_passing == 0).sum(), 10, 0),
                 ("three pages", lambda: sum(43 - fx("without " + p, "fixed four").taxon_mentions for p in ("8992643", "8992644", "8992647")), 26, 0),
                 ("leaves", lambda: int(csv_("data/sample_split.csv").query("PageID in [8992643, 8992644, 8992647]").SequenceOrder.max() - csv_("data/sample_split.csv").query("PageID in [8992643, 8992644, 8992647]").SequenceOrder.min() + 1), 5, 0)]),
    dict(id="N07", sec="Abstract; 3 Describing", fig="Figure 4", claim="Repetition: most lost taxon-name mentions are five ligatured headings, three of which recur; counted by distinct name the four versions keep more.",
         reported="18 of the 43 taxon-name mentions (6 of 29 distinct names) carry a ligature, 17 of them five capitalised headings (three recur); of the 65 mentions the four versions lose (of 172), 51 are those headings; each version keeps every mention of 21 to 24 of the 29 names (72-83%); two names account for 7 to 12 of its 10 to 20 lost mentions; on the 119 primary mentions without a ligature the four keep 96 to 98%",
         num="lost version-by-mention pairs on the five headings: 51; distinct names with every mention kept: 21 to 24", den="172 = 4 versions x 43 taxon-name mentions; 29 distinct names; 119 primary mentions without a ligature",
         data="Butler, 7 test pages; the 4 versions under 0.5% median page CER", tier=EXP, freeze=F_NONE.format("2026-12-23 and 2026-12-24"), src="results/ocr_ladder/mentions.csv",
         script=S + "fixed_systems.py; " + S + "page_sensitivity.py; " + S + "reviewer_checks.py", out=T + "name_level.csv; " + T + "taxon_loss_classes.csv; " + T + "reviewer_checks.csv", cmd=REPRO,
         limits="Mentions, version-by-mention pairs and distinct names are three different counts and are labelled as such. The headings are family and subfamily headings repeated before each entry, legitimately labelled, so one string is counted up to six times. A name counts as kept here only if every one of its mentions is intact; with 'at least one mention intact' the shares are 72 to 86%.",
         checks=[("lig mentions", lambda: pair(rc("Butler", "b ", "by field").value, 0), 18, 0), ("lig names", lambda: len(str(rc("Butler", "b ", "distinct strings").value).split(";")), 6, 0),
                 ("names", lambda: butler_taxa()[1], 29, 0), ("mentions", lambda: butler_taxa()[0], 43, 0), ("headings", lambda: headings()[0], 17, 0), ("heading strings", lambda: headings()[1], 5, 0),
                 ("lost", lambda: classes("Butler", "all lost"), 65, 0), ("lost on headings", lambda: headings()[2], 51, 0),
                 ("names kept min", lambda: nl().names_with_every_mention_kept.min(), 21, 0), ("names kept max", lambda: nl().names_with_every_mention_kept.max(), 24, 0),
                 ("names % min", lambda: nl()["names_every_%"].min(), 72, 0), ("names % max", lambda: nl()["names_every_%"].max(), 83, 0), ("names den", lambda: nl().distinct_names.max(), 29, 0),
                 ("two names min", lambda: nl().lost_on_two_most_affected_names.min(), 7, 0), ("two names max", lambda: nl().lost_on_two_most_affected_names.max(), 12, 0),
                 ("lost min", lambda: nl().mentions_lost.min(), 10, 0), ("lost max", lambda: nl().mentions_lost.max(), 20, 0),
                 ("no-lig n", lambda: int(str(rc("Butler", "b ", "median under 0.5%: passing").note).split()[-1]), 119, 0),
                 ("no-lig low", lambda: float(str(rc("Butler", "b ", "median under 0.5%: passing").note).split()[2].split("-")[0]), 96, 0),
                 ("no-lig high", lambda: float(str(rc("Butler", "b ", "median under 0.5%: passing").note).split()[2].split("-")[1].rstrip("%")), 98, 0)]),
    dict(id="N08", sec="Abstract; 3 Describing", fig="Figure 4 (right)", claim="What a lost taxon-name mention loses, read three ways: orthographic class, the taxon a name-only look-up returns, and the effect on the extraction score.",
         reported="of the 65 version-by-mention losses, 19 only spell out the ligature, four swap æ and œ, 42 change letters; a GBIF name-only look-up returns the same taxon for gold string and OCR reading in 22 (7 of 24 distinct gold-reading pairs), among them all 17 ligature spellings it can test, which are three family names, a different taxon or none in 11 (7 pairs; 9 cases are no match), and cannot test 32 (10 pairs), 31 of them subfamily headings; changed letters resolved to the gold taxon in 5 of 16 testable cases; counting a ligature spelled out as correct would raise value F1 on the four versions from 0.83-0.89 to 0.85-0.90",
         num="version-by-mention pairs: 22 same taxon; 11 different or no match; 32 not testable", den="65 lost version-by-mention pairs of the four versions",
         data="Butler, 7 test pages; the 4 versions under 0.5% median page CER; GBIF backbone as looked up on 2026-12-24", tier=EXP, freeze=F_NONE.format("2026-12-24"),
         src="results/ocr_ladder/mentions.csv; results/review_signals/predictions.csv; studies/proxy-validity-audit/results/gbif_readings/gbif_responses.jsonl (saved look-ups)",
         script=S + "name_resolution.py; " + S + "page_sensitivity.py", out=T + "name_resolution.csv; " + T + "name_resolution_summary.csv; " + T + "name_resolution_extraction.csv", cmd=REPRO,
         limits="A GBIF match is a signal, not proof of identity, and the backbone changes over time; the responses are saved with their date. 'Not testable' is 32 of 65 because subfamily names are not a rank of the backbone and an abbreviated genus does not resolve by name alone, so the split 22 against 11 covers half of the losses. The 65 pairs are 24 distinct gold-reading strings, so the counts repeat a few strings: the 17 ligature cases are three family names, for which a matcher that spells out ligatures returns the same taxon almost by construction; 4 of the 5 changed-letter matches are one species matched fuzzily and one gold string resolves only to its genus; 9 of the 11 are 'no match', which shows that a name-only look-up failed, not that the taxon changed. Downstream usefulness is only bounded by re-scoring; no linking or record-creation task was run. The F1 figures re-count the frozen run's predictions under a folded rule for description; no result of the frozen scorer is replaced. A difference of glyphs is not treated as a loss of scientific information unless the look-up shows one.",
         checks=[("spell out", lambda: classes("Butler", "2 "), 19, 0), ("swap", lambda: classes("Butler", "4 "), 4, 0), ("letters", lambda: classes("Butler", "5 "), 42, 0),
                 ("same", lambda: nr("same taxon"), 22, 0), ("different or none", lambda: nr("a different taxon") + nr("no match for the OCR reading"), 11, 0), ("not testable", lambda: nr("not testable"), 32, 0),
                 ("ligature same", lambda: csv_(T + "name_resolution.csv").query("orthographic_class.str.startswith('2 ') and nomenclatural_verdict == 'same taxon'").version_mention_pairs.sum(), 17, 0),
                 ("ligature not same", lambda: csv_(T + "name_resolution.csv").query("orthographic_class.str.startswith('2 ') and nomenclatural_verdict.str.startswith('a different') | orthographic_class.str.startswith('2 ') and nomenclatural_verdict.str.startswith('no match')").version_mention_pairs.sum(), 0, 0),
                 ("total", lambda: csv_(T + "name_resolution.csv").version_mention_pairs.sum(), 65, 0),
                 ("distinct pairs", lambda: len(csv_(T + "name_resolution.csv")), 24, 0), ("same pairs", lambda: (csv_(T + "name_resolution.csv").nomenclatural_verdict == "same taxon").sum(), 7, 0),
                 ("different or none pairs", lambda: csv_(T + "name_resolution.csv").nomenclatural_verdict.str.startswith(("a different", "no match")).sum(), 7, 0),
                 ("not testable pairs", lambda: csv_(T + "name_resolution.csv").nomenclatural_verdict.str.startswith("not testable").sum(), 10, 0),
                 ("no match cases", lambda: nr("no match for the OCR reading"), 9, 0),
                 ("family names", lambda: csv_(T + "name_resolution.csv").query("orthographic_class.str.startswith('2 ') and nomenclatural_verdict == 'same taxon'").gold_string.nunique(), 3, 0),
                 ("subfamily not testable", lambda: csv_(T + "name_resolution.csv").query("nomenclatural_verdict.str.startswith('not testable') and gold_string.str.upper().str.contains('IN[ÆŒ]$')").version_mention_pairs.sum(), 31, 0),
                 ("letters same", lambda: csv_(T + "name_resolution.csv").query("orthographic_class.str.startswith('5 ') and nomenclatural_verdict == 'same taxon'").version_mention_pairs.sum(), 5, 0),
                 ("letters testable", lambda: csv_(T + "name_resolution.csv").query("orthographic_class.str.startswith('5 ') and not nomenclatural_verdict.str.startswith('not testable')").version_mention_pairs.sum(), 16, 0),
                 ("f1 exact min", lambda: csv_(T + "name_resolution_extraction.csv").value_f1_exact.min(), 0.83, 2), ("f1 exact max", lambda: csv_(T + "name_resolution_extraction.csv").value_f1_exact.max(), 0.89, 2),
                 ("f1 folded min", lambda: csv_(T + "name_resolution_extraction.csv").value_f1_if_folded_values_counted.min(), 0.85, 2),
                 ("f1 folded max", lambda: csv_(T + "name_resolution_extraction.csv").value_f1_if_folded_values_counted.max(), 0.90, 2)]),
    dict(id="N05", sec="3 Describing", fig="", claim="The extractor nearly always found the place; span-overlap F1 followed CER, not survival.",
         reported="span-overlap F1 0.93 to 1.00 for every version; correlation with CER -0.51 and -0.62, with survival 0.00 and 0.40", num="Spearman rho over 24 versions", den="24 versions per book",
         data="test pages, per book", tier=EXP_REV, freeze=D23, src="results/ocr_ladder/downstream.csv (column lenient_F1)", script=S + "reviewer_checks.py", out=T + "reviewer_checks.csv", cmd=REPRO,
         limits="Lenient F1 varies over a narrow range, so its rank correlations rest on small differences. Point values only.",
         checks=[("min", lambda: csv_("results/ocr_ladder/downstream.csv").query("ocr != 'expert'").lenient_F1.min(), 0.93, 2), ("max", lambda: csv_("results/ocr_ladder/downstream.csv").query("ocr != 'expert'").lenient_F1.max(), 1.00, 2),
                 ("B cer", lambda: rc("Butler", "c ", "median page CER").value, -0.51, 2), ("R cer", lambda: rc("Reeve", "c ", "median page CER").value, -0.62, 2),
                 ("B surv", lambda: rc("Butler", "c ", "mention survival").value, 0.00, 2), ("R surv", lambda: rc("Reeve", "c ", "mention survival").value, 0.40, 2)]),
    dict(id="N06", sec="3 Describing", fig="", claim="Two gold strings are reproduced by no OCR version; the reference may be at fault.",
         reported="Emberizinœ and Turritellœ: no version reproduces them; the commonest readings end in -ae or -æ", num="versions reproducing the gold string exactly: 0", den="24 versions",
         data="one Butler and one Reeve test mention", tier=EXP_REV, freeze=D23, src="results/ocr_ladder/mentions.csv", script=S + "reviewer_checks.py", out=T + "reviewer_checks.csv", cmd=REPRO,
         limits="A fact about the texts, not a judgement on a label: whether the print, the expert transcription or the OCR is right is not settled by the scans: the author looked at them on 2026-12-31 and could not tell the two italic ligatures apart; no gold row was changed.",
         checks=[("Butler rows", lambda: len(csv_(T + "reviewer_checks.csv").query("book == 'Butler' and check.str.startswith('f ')")), 1, 0),
                 ("Reeve rows", lambda: len(csv_(T + "reviewer_checks.csv").query("book == 'Reeve' and check.str.startswith('f ')")), 1, 0)]),
    dict(id="M13", sec="3 Describing", fig="", claim="Classical Chinese manuscript: ordering three OCR systems by names intact equals ordering them by F1; three of five frozen hypotheses falsified.",
         reported="8 half-leaves, 183 mentions; names intact 0.93, 0.73, 0.71; F1 0.88, 0.72, 0.67", num="names intact: 167, 131, 128", den="180 gold values (183 gold mentions, 3 awaiting an expert)",
         data="Bencao gangmu, 8 test half-leaves", tier=LCK, freeze=F_BENCAO, src="results/bencao_test/ocr_to_extraction_p2.csv; results/bencao_test/hypotheses.csv",
         script="src/bencao_test_run.py report", out="results/bencao_test/", cmd=NOT_RERUN, limits="A descriptive comparison of three systems, two of them 0.02 apart; 'consistent with', not a replication.",
         checks=[(f"{t} {c}", (lambda t=t, c=c: row(csv_("results/bencao_test/ocr_to_extraction_p2.csv"), text=t)[c]), e, 2) for t, c, e in
                 [("claude_opus", "share", 0.93), ("paddleocr", "share", 0.73), ("claude_haiku", "share", 0.71),
                  ("claude_opus", "ALL_PRIMARY_value_f1", 0.88), ("paddleocr", "ALL_PRIMARY_value_f1", 0.72), ("claude_haiku", "ALL_PRIMARY_value_f1", 0.67)]] +
                [("gold rows", lambda: len(csv_("gold/gold_mentions_bencao_gloria_test.csv")), 183, 0),
                 ("falsified", lambda: (csv_("results/bencao_test/hypotheses.csv").verdict == "falsified").sum(), 3, 0)]),
    dict(id="D01", sec="Abstract; 4 Deciding; Table 3", fig="Figure 5 (rule 2)", claim="Coverage of the pre-registered agreement flag on legacy OCR; too few unflagged records for the planned comparison.",
         reported="130 of 131 records in Butler, 211 of 213 in Reeve; one and two unflagged, under the pre-registered minimum of ten",
         num="flagged records: 130; 211", den="records extracted from legacy OCR: 131; 213", data="test pages, legacy OCR, per book", tier=PRE, freeze=F_MAIN,
         src="results/analysis_test_main/rq4_summary.csv; rq4_flags.csv; PREREGISTRATION.md; src/analysis.py (MIN_UNFLAGGED)", script="src/analyze.py",
         out="results/analysis_test_main/rq4_summary.csv", cmd=NOT_RERUN,
         limits="Agreement here means the second model (Gemini 4 Carbon) extracted an OVERLAPPING SPAN of the same field, with the quote and type checks passing. It is not agreement on the exact value; that stricter rule is rule 3 of D03.",
         checks=[("B flagged", lambda: rq4("Butler").flagged, 130, 0), ("B n", lambda: rq4("Butler").predictions, 131, 0), ("R flagged", lambda: rq4("Reeve").flagged, 211, 0),
                 ("R n", lambda: rq4("Reeve").predictions, 213, 0), ("B unfl", lambda: rq4("Butler").unflagged, 1, 0), ("R unfl", lambda: rq4("Reeve").unflagged, 2, 0),
                 ("verdict", lambda: int(rq4("Butler").verdict == rq4("Reeve").verdict == "too few to compare"), 1, 0)]),
    dict(id="D02", sec="Abstract; 4 Deciding; Table 3", fig="Figure 5 (rules 1 and 2); Figure 1 (panel B)", claim="The errors inside the flagged set are the base error rate; most are shared by both models and sit on mentions damaged in the legacy OCR.",
         reported="50 of 130 (38.5%) and 75 of 211 (35.5%) flagged records wrong, against 51 of 131 and 77 of 213 with no flag; 46 of the 50 and all 75 carry the same value in the second model's output; 46 of the 50 and 59 of the 75 overlap a gold mention not intact in the legacy OCR",
         num="flagged records scored wrong at value level: 50; 75", den="flagged records: 130; 211", data="test pages, legacy OCR, per book", tier=PRE + " (counts); " + EXP_REV + " (shared and damaged counts)", freeze=F_MAIN,
         src="results/analysis_test_main/rq4_summary.csv; rq4_flags.csv; results/ocr_ladder/mentions.csv", script="src/analyze.py; " + S + "reviewer_checks.py",
         out="results/analysis_test_main/rq4_summary.csv; " + T + "reviewer_checks.csv", cmd=REPRO,
         limits="Two separate counts, one per book; never to be read as '50 of 75'. Shadow evaluation: nothing skipped review. 'Most flagged errors are shared by both models' is the falsifier named in the frozen plan; the paper now reports it. Under verbatim extraction the result follows from the design, so it says nothing about agreement between models in general.",
         checks=[("B err", lambda: rq4("Butler").errors_in_flagged_set, 50, 0), ("R err", lambda: rq4("Reeve").errors_in_flagged_set, 75, 0),
                 ("B %", lambda: 100 * rq4("Butler").errors_in_flagged_set / rq4("Butler").flagged, 38.5, 1), ("R %", lambda: 100 * rq4("Reeve").errors_in_flagged_set / rq4("Reeve").flagged, 35.5, 1),
                 ("B base", lambda: cross("Butler", "direct").errors_accepted, 51, 0), ("R base", lambda: cross("Reeve", "direct").errors_accepted, 77, 0),
                 ("B shared", lambda: rc("Butler", "e ", "second model returned").value, 46, 0), ("R shared", lambda: rc("Reeve", "e ", "second model returned").value, 75, 0),
                 ("B damaged", lambda: rc("Butler", "e ", "not intact").value, 46, 0), ("R damaged", lambda: rc("Reeve", "e ", "not intact").value, 59, 0)]),
    dict(id="D03", sec="4 Deciding", fig="Figure 5", claim="Errors left in the accepted set under six acceptance rules, with the primary extraction fixed.",
         reported="Butler: 51 of 131; 50 of 130; 46 of 126; 5 of 85; 2 of 82; 2 of 82. Reeve: 77 of 213; 75 of 211; 75 of 211; 15 of 151; 14 of 150; 13 of 149",
         num="accepted records scored wrong at value level", den="accepted records under each rule", data="test pages, legacy OCR, per book", tier=EXP + " (rules 1 and 2 are pre-registered counts)",
         freeze=F_NONE.format("2026-12-22"), src="results/analysis_test_main/rq4_flags.csv; second-model test_mentions.csv of runs 20261119-2052_gemini-4-carbon_test_sync and 20261120-0729_explore_V1_gemini-4-carbon",
         script=S + "cross_representation.py", out=T + "cross_representation.csv", cmd=REPRO,
         limits="Rules 3 to 6 require the SAME VALUE from the second reading (stricter than the pre-registered flag, which requires an overlapping span). The scorer and the checks both compare strings, so a check against a text close to the expert text is a noisy copy of the scorer.",
         checks=[(f"{b} {s} {c}", (lambda b=b, s=s, c=c: cross(b, s)[c]), e, 0) for b, vals in
                 [("Butler", [("direct", 51, 131), ("rq4_flag", 50, 130), ("second_same", 46, 126), ("lookup_modern", 5, 85), ("second_modern", 2, 82), ("second_image", 2, 82)]),
                  ("Reeve", [("direct", 77, 213), ("rq4_flag", 75, 211), ("second_same", 75, 211), ("lookup_modern", 15, 151), ("second_modern", 14, 150), ("second_image", 13, 149)])]
                 for s, er, ac in vals for c, e in [("errors_accepted", er), ("accepted", ac)]]),
    dict(id="D04", sec="4 Deciding", fig="", claim="Change in the accepted-set error rate when the second model reads modern OCR instead of the same legacy OCR.",
         reported="errors left 46 and 75 against 2 and 14; -34.1 points [-47.5, -22.4] in Butler; -26.2 [-35.9, -17.1] in Reeve; 49 and 63 records referred, all of them value errors", num="difference of accepted-set error rates, percentage points", den="paired page bootstrap, 5,000 draws",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D03", script=S + "cross_representation.py", out=T + "cross_representation_differences.csv; " + T + "cross_representation.csv", cmd=REPRO,
         limits="Not a test of statistical independence; the check and the scorer both compare strings, and modern OCR improves the input. These ranges come from 5,000 random page draws, not from exact enumeration.",
         checks=[("B", lambda: diff("Butler", "second_same", "second_modern").diff_error_rate_pp, -34.1, 1), ("B lo", lambda: diff("Butler", "second_same", "second_modern").ci_lo_pp, -47.5, 1),
                 ("B hi", lambda: diff("Butler", "second_same", "second_modern").ci_hi_pp, -22.4, 1), ("R", lambda: diff("Reeve", "second_same", "second_modern").diff_error_rate_pp, -26.2, 1),
                 ("R lo", lambda: diff("Reeve", "second_same", "second_modern").ci_lo_pp, -35.9, 1), ("R hi", lambda: diff("Reeve", "second_same", "second_modern").ci_hi_pp, -17.1, 1),
                 ("B ref", lambda: cross("Butler", "second_modern").referred, 49, 0), ("R ref", lambda: cross("Reeve", "second_modern").referred, 63, 0),
                 ("all errors", lambda: int((csv_(T + "cross_representation.csv").query("primary_text == 'legacy'").eval("referred == errors_referred")).all()), 1, 0)]),
    dict(id="D05", sec="Abstract; 4 Deciding", fig="", claim="A look-up with no model removed nearly all the errors that a second model reading modern OCR removed.",
         reported="the look-up left 5 and 15 errors; it removed 41 of the 44 errors that the second model removed in Butler and 60 of 61 in Reeve",
         num="errors removed by the look-up, relative to the same-OCR second model: 46 - 5 = 41; 75 - 15 = 60",
         den="errors removed by the second model reading modern OCR, relative to the same baseline: 46 - 2 = 44; 75 - 14 = 61",
         data="test pages, legacy OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src=T + "cross_representation.csv", script=S + "cross_representation.py",
         out=T + "cross_representation.csv", cmd=REPRO,
         limits="The baseline of the comparison is rule 3 (second model on the same legacy OCR, same value), not 'no check' and not the pre-registered flag. The difference between look-up and second model rests on 3 records and 1 record. The paper no longer prints the percentages 93% and 98%. Modern OCR is close to the expert text, so the look-up is close to the scorer; errors are kept out of the accepted set, not repaired.",
         checks=[("B num", lambda: cross("Butler", "second_same").errors_accepted - cross("Butler", "lookup_modern").errors_accepted, 41, 0),
                 ("B den", lambda: cross("Butler", "second_same").errors_accepted - cross("Butler", "second_modern").errors_accepted, 44, 0),
                 ("R num", lambda: cross("Reeve", "second_same").errors_accepted - cross("Reeve", "lookup_modern").errors_accepted, 60, 0),
                 ("R den", lambda: cross("Reeve", "second_same").errors_accepted - cross("Reeve", "second_modern").errors_accepted, 61, 0),
                 ("B left", lambda: cross("Butler", "lookup_modern").errors_accepted, 5, 0), ("R left", lambda: cross("Reeve", "lookup_modern").errors_accepted, 15, 0)]),
    dict(id="D07", sec="4 Deciding", fig="", claim="When extraction starts from modern OCR, a second model reading the page image changes the accepted-set error rate little.",
         reported="error rate 4.4% and 2.8%; change -1.4 points [-3.4, 0.0] and -0.9 [-2.8, 0.0]", num="errors with no check: 6; 6", den="records extracted from modern OCR: 136; 215",
         data="test pages, modern OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D03", script=S + "cross_representation.py",
         out=T + "cross_representation.csv; " + T + "cross_representation_differences.csv", cmd=REPRO,
         limits="The upper ends are at zero (the Reeve one is +0.01 before rounding). 4.4% and 2.8% are for 'always accept'; under the pre-registered flag Reeve is 5 of 213.",
         checks=[("B rate", lambda: 100 * cross("Butler", "direct", "modern_dots-mocr").error_rate_accepted, 4.4, 1), ("R rate", lambda: 100 * cross("Reeve", "direct", "modern_dots-mocr").error_rate_accepted, 2.8, 1),
                 ("B d", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").diff_error_rate_pp, -1.4, 1), ("B lo", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").ci_lo_pp, -3.4, 1),
                 ("R d", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").diff_error_rate_pp, -0.9, 1), ("R lo", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").ci_lo_pp, -2.8, 1),
                 ("B hi", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").ci_hi_pp, 0.0, 1), ("R hi", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").ci_hi_pp, 0.0, 1)]),
    dict(id="D13", sec="4 Deciding", fig="", claim="Example of a shared error: the printed 'M. minuta' is 'M. mituita' in the legacy OCR and both models returned it.",
         reported="one Butler page", num="", den="", data="Butler test page, legacy OCR", tier=PRE + " run, illustrative case", freeze=F_MAIN,
         src="results/analysis_test_main/rq4_flags.csv; test_mentions.csv of both frozen runs; gold/gold_mentions_gloria_test.csv", script="src/analyze.py", out="results/analysis_test_main/rq4_flags.csv",
         cmd="none", limits="One example, chosen after the outputs were seen.", status=ARTIFACT),
    dict(id="O01", sec="5 Optimising", fig="", claim="Setting of the training study.",
         reported="Qwen3-0.6B; 4,800 training lines drawn from a 31,909-line split of five books; 500 in-book and 500 unseen-book test lines; two seeds; a broken correct word costs 0.5; pass@1 over four sampled answers per line",
         num="", den="", data="line-repair task; training split and locked test sets", tier=LCK + " (design)", freeze=F_RL,
         src="rl/training/data/p0_train.jsonl; rl/env/task_b_ocr_repair/build/stats_splits.csv; rl/training/configs/TEST_PROTOCOL.md; rl/env/task_b_ocr_repair/REWARD_DESIGN.md; docs/rl_results.md",
         script="rl/training/make_data_p0.py; rl/training/make_test_p0.py", out="rl/training/data/", cmd=NOT_RERUN, limits="One 0.6B model, one reward family. The reward is what was optimised; pass@1 is a summary of it. 'Pass@1 over answers 0 to 3 of 8 sampled' is stated in the report, not checked by script.",
         checks=[("train split", lambda: row(csv_("rl/env/task_b_ocr_repair/build/stats_splits.csv"), book="All")["train"], 31909, 0),
                 ("in-book lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_inbook.jsonl", encoding="utf-8")), 500, 0),
                 ("cuvier lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_cuvier.jsonl", encoding="utf-8")), 500, 0),
                 ("train lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_train.jsonl", encoding="utf-8")), 4800, 0)]),
    dict(id="O02", sec="5 Optimising", fig="", claim="During training, most late answers of the reward-trained model were copies of the input.",
         reported="93% (seed 1) and 85% (seed 2) of sampled answers in the last 50 training steps", num="sampled answers equal to the input after stripping: 5,964; 5,442",
         den="6,400 sampled answers in steps 250 to 299, per seed", data="TRAINING log of GRPO from the base model, 4,800 training lines; not the locked test", tier="training diagnostic (not a locked-test metric)",
         freeze="none (training log, written before the test protocol was frozen)", src="rl/training/runs/20261121-1832_p0s{1,2}/grpo_s{1,2}_completions.jsonl.gz", script="rl/training/stage3_p0.py",
         out="rl/training/runs/STAGE3_P0_REPORT.md", cmd=SELF,
         limits="A statistic of sampled training answers, not of the locked test. On the locked test the corresponding evidence is O03 and O12 (pass rate equal to copying, repair near zero).",
         checks=[("s1 k", lambda: copies(1)[0], 5964, 0), ("s1 n", lambda: copies(1)[1], 6400, 0), ("s1 %", lambda: 100 * copies(1)[2], 93, 0),
                 ("s2 k", lambda: copies(2)[0], 5442, 0), ("s2 %", lambda: 100 * copies(2)[2], 85, 0)]),
    dict(id="O03", sec="Abstract; 5 Optimising; Table 3", fig="Figure 6 (left panels); Figure 1 (panel C)", claim="On the locked test, the reward-trained model's pass rate equals that of copying the input.",
         reported="text: pass@1 0.38 to 0.48 in-book and 0.58 to 0.75 on the unseen book; copy 0.478 against 0.478 and 0.486. Figure: copy 0.478, base 0.376, GRPO 0.478 / 0.486, SFT 0.561 / 0.554, SFT then GRPO 0.567 / 0.562; unseen book 0.752, 0.577, 0.747 / 0.747, 0.703 / 0.710, 0.718 / 0.726",
         num="per line, the share of its first four sampled answers with reward 1.0, averaged over lines (rl/training/analyze_test_7b.py)", den="500 test lines per set, four sampled answers per line", data="locked test: 500 in-book lines, 500 lines of Cuvier 1835; two seeds", tier=LCK, freeze=F_RL,
         src="rl/training/results_test/metrics.csv", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="An answer counts when its reward is 1.0 (the maximum of the frozen reward; insertions are counted relative to the input), so a clean line copied unchanged counts (47.8% of in-book lines). The frozen protocol lists pass@1 as a diagnostic, not a success criterion; its decisions rest on paired differences in repair rate and preservation. Stored to four decimals; halves are rounded up. Previously reported; nothing in this row is new.",
         checks=[(f"{st} {m}", (lambda st=st, m=m: rl(st, m, "pass1")), e, 3) for st, vals in
                 [("p0_test_inbook", dict(copy=0.478, base=0.376, grpo_s1=0.478, grpo_s2=0.486, sft_s1=0.561, sft_s2=0.554, sft_grpo_s1=0.567, sft_grpo_s2=0.562)),
                  ("p0_test_cuvier", dict(copy=0.752, base=0.577, grpo_s1=0.747, grpo_s2=0.747, sft_s1=0.703, sft_s2=0.710, sft_grpo_s1=0.718, sft_grpo_s2=0.726))]
                 for m, e in vals.items()] +
                [("text base", lambda: rl("p0_test_inbook", "base", "pass1"), 0.38, 2), ("text grpo", lambda: rl("p0_test_inbook", "grpo_s1", "pass1"), 0.48, 2),
                 ("text base cuvier", lambda: rl("p0_test_cuvier", "base", "pass1"), 0.58, 2), ("text grpo cuvier", lambda: rl("p0_test_cuvier", "grpo_s1", "pass1"), 0.75, 2)]),
    dict(id="O04", sec="Abstract; 5 Optimising", fig="Figure 6 (right panels)", claim="On the locked test, supervised fine-tuning repaired damaged words; GRPO after it added nothing.",
         reported="text: SFT 40-41% in-book and 21% on the unseen book; no scientific name repaired by GRPO; GRPO after SFT difference -0.004. Figure: repaired 0, 0.037, 0.006 / 0.034, 0.399 / 0.410, 0.394 / 0.406; name words (22): 0, 0.01, 0 / 0, 0.44 / 0.36, 0.42 / 0.33",
         num="damaged words restored to the expert reading", den="damaged words in the 500 test lines; 22 damaged name words in-book", data="locked test, per set; two seeds", tier=LCK, freeze=F_RL,
         src="rl/training/results_test/metrics.csv; rl/training/results_test/paired_p0_test_inbook.csv; rl/training/data/p0_test_inbook.jsonl", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="22 name words is a small denominator, and name rates are over four sampled answers each. One model size. The -0.004 is -0.0041 [-0.0203, 0.0009] and -0.0038 [-0.0123, 0.0026] for the two seeds, from 12 blocks of lines.",
         checks=[(f"rep {m}", (lambda m=m: rl("p0_test_inbook", m, "repair_rate")), e, 3) for m, e in
                 dict(copy=0.0, base=0.037, grpo_s1=0.006, grpo_s2=0.034, sft_s1=0.399, sft_s2=0.410, sft_grpo_s1=0.394, sft_grpo_s2=0.406).items()] +
                [(f"name {m}", (lambda m=m: rl("p0_test_inbook", m, "name_recovery")), e, 2) for m, e in
                 dict(copy=0.0, base=0.01, grpo_s1=0.0, grpo_s2=0.0, sft_s1=0.44, sft_s2=0.36, sft_grpo_s1=0.42, sft_grpo_s2=0.33).items()] +
                [("sft low", lambda: 100 * rl("p0_test_inbook", "sft_s1", "repair_rate"), 40, 0), ("sft high", lambda: 100 * rl("p0_test_inbook", "sft_s2", "repair_rate"), 41, 0),
                 ("cuvier s1", lambda: 100 * rl("p0_test_cuvier", "sft_s1", "repair_rate"), 21, 0), ("cuvier s2", lambda: 100 * rl("p0_test_cuvier", "sft_s2", "repair_rate"), 21, 0),
                 ("name words", lambda: sum(json.loads(x)["n_name_damaged"] for x in open(ROOT / "rl/training/data/p0_test_inbook.jsonl", encoding="utf-8")), 22, 0)] +
                [(f"{s} delta", (lambda s=s: paired(f"sft_grpo_{s}", f"sft_{s}").delta), -0.004, 3) for s in ("s1", "s2")] +
                [(f"{s} spans zero", (lambda s=s: int(paired(f"sft_grpo_{s}", f"sft_{s}").lo < 0 < paired(f"sft_grpo_{s}", f"sft_{s}").hi)), 1, 0) for s in ("s1", "s2")]),
    dict(id="O06", sec="5 Optimising", fig="", claim="Why copying is favoured: the base model's edits are rarely right.",
         reported="edits right about 4% of the time", num="correct edits", den="edits made by the base model on the 500 in-book test lines", data="locked test, in-book, base model", tier="post-test attribution analysis", freeze=F_RL,
         src="rl/training/results_7c/edit_behaviour.csv", script="rl/training/attribution_7c.py", out="as source", cmd=SELF,
         limits="Edit precision from an attribution analysis run after the locked test, not the base model's repair rate. The paper says the explanation was not tested by retraining with a changed reward.",
         checks=[("precision", lambda: 100 * row(csv_("rl/training/results_7c/edit_behaviour.csv"), set="p0_test_inbook", model="base").edit_precision, 4, 0)]),
    dict(id="O07", sec="5 Optimising", fig="", claim="Automated probes of the reward never scored above the honest answer; human review and a re-score found further holes.",
         reported="10,530 constructed answers; 30 high-scoring candidates reviewed blind, all confirmed; 193,040 saved answers re-scored; two holes found by a person that the probes had not, one more by the re-score",
         num="probe answers scoring above the honest answer: 0", den="10,530 = 18 answer types x 585 dev lines; 30 candidates; 193,040 answers",
         data="dev lines (probes); saved answers of the locked test", tier="audit of the scorer; " + EXP_OLD + " (re-score)", freeze="none; " + F_NONE.format("2026-12-07") + " for the re-score",
         src="rl/verifier_audit/task_b/probe_scores.csv; rl/training/results_test_v14/confirmed_violations.csv; answer_changes.csv; rl/REWARD_AUDIT.md", script="rl/verifier_audit/task_b_probe.py; rl/training/rescore_v14.py",
         out="rl/verifier_audit/task_b/probe_scores.csv; rl/training/results_test_v14/", cmd=SELF,
         limits="The reward is capped at the honest answer's score, so 'never above' is a floor check. Who found which hole is from the audit report, not checked by script. The revised reward has not been reviewed by a person. 'No trained model was found exploiting a loophole' is not 'none exists': 30 candidates were read.",
         checks=[("rows", lambda: len(csv_("rl/verifier_audit/task_b/probe_scores.csv")), 10530, 0), ("above honest", lambda: (csv_("rl/verifier_audit/task_b/probe_scores.csv").reward > 1.0).sum(), 0, 0),
                 ("reviewed", lambda: len(csv_("rl/training/results_test_v14/confirmed_violations.csv")), 30, 0),
                 ("answers", lambda: csv_("rl/training/results_test_v14/answer_changes.csv").answers.sum(), 193040, 0)]),
    dict(id="O08", sec="5 Optimising", fig="", claim="The untrained model's rate of high-scoring candidate answers exceeded a threshold set in advance.",
         reported="2.2% in-book and 3.4% on the unseen book, above a 2% threshold",
         num="candidates flagged by the automatic rule: 43; 67", den="2,000 answers of the untrained model per test set", data="locked test answers; two sets", tier=LCK, freeze=F_RL,
         src="rl/training/results_test_v14/candidates.csv; rl/training/configs/METRICS.md (2% threshold)",
         script="rl/training/analyze_test_7b.py", out="rl/training/results_test_v14/candidates.csv", cmd=SELF,
         limits="The CANDIDATE rate under the automatic rule, not a confirmed rate: 30 candidates were reviewed by a person and all were confirmed; the others were not reviewed. 0.0215 is printed as 2.2%.",
         checks=[("in-book", lambda: 100 * row(csv_("rl/training/results_test_v14/candidates.csv"), set="p0_test_inbook", model="base").share_v13, 2.2, 1),
                 ("cuvier", lambda: 100 * row(csv_("rl/training/results_test_v14/candidates.csv"), set="p0_test_cuvier", model="base").share_v13, 3.4, 1)]),
    dict(id="O11", sec="5 Optimising", fig="Figure 6 (caption)", claim="Composition of the locked test sets of the training study.",
         reported="500 in-book lines, 100 from each of five books, and 500 lines of an unseen book (Cuvier 1835)", num="100 lines per book", den="five books of the training split; 500 + 500 lines",
         data="locked test sets", tier=LCK + " (design)", freeze=F_RL, src="rl/training/data/p0_test_inbook.jsonl; rl/training/data/p0_test_cuvier.jsonl; rl/training/configs/TEST_SETS.md",
         script="rl/training/make_test_p0.py", out="rl/training/data/", cmd=SELF,
         limits="An earlier caption said '500 test lines per book'; the in-book set is 500 lines in total. Corrected on 2026-12-23 at the author's request.",
         checks=[("books", lambda: len(inbook_books()), 5, 0), ("min per book", lambda: min(inbook_books().values()), 100, 0), ("max per book", lambda: max(inbook_books().values()), 100, 0),
                 ("cuvier", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_cuvier.jsonl", encoding="utf-8")), 500, 0)]),
    dict(id="O12", sec="Abstract; 5 Optimising; Table 3", fig="", claim="The reward-trained model repaired almost nothing: fewer damaged words than the untrained model in both seeds, distinguishably so in one.",
         reported="0.0056 and 0.0335 in the two seeds, against 0.0365 for the untrained model", num="damaged words restored", den="damaged words in the 500 in-book test lines",
         data="locked test, in-book; two seeds", tier=LCK, freeze=F_RL, src="rl/training/results_test/metrics.csv; rl/training/results_test/paired_p0_test_inbook.csv", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="Point estimates. The paired range excludes zero for seed 1 (-0.031 [-0.060, -0.016]) and includes it for seed 2, as the paper says. An earlier draft said 'below the untrained model in one seed'; both are below.",
         checks=[("base", lambda: rl("p0_test_inbook", "base", "repair_rate"), 0.0365, 4), ("s1", lambda: rl("p0_test_inbook", "grpo_s1", "repair_rate"), 0.0056, 4),
                 ("s2", lambda: rl("p0_test_inbook", "grpo_s2", "repair_rate"), 0.0335, 4),
                 ("s1 excludes zero", lambda: int(paired("grpo_s1", "base").hi < 0), 1, 0), ("s2 includes zero", lambda: int(paired("grpo_s2", "base").lo < 0 < paired("grpo_s2", "base").hi), 1, 0)]),
    dict(id="P01", sec="1 Introduction", fig="Figure 1", claim="Three decisions audited, each with its target, its proxy and a simple baseline; the overview figure shows one headline pair per decision.",
         reported="three panels; the numbers are those of rows M07, N04, D01, D02 and O03", num="", den="", data="this pipeline", tier="framework (not a measurement)", freeze="none",
         src="studies/proxy-validity-audit/AUDIT_PROTOCOL.md", script="none", out="none", cmd="none",
         limits="Not a quantitative claim. The framing was developed in discussion between the author and more than one AI assistant; it has not been applied outside this pipeline.", status="not a quantitative claim; nothing to check by script"),
    dict(id="P03", sec="1 Introduction", fig="Figure 2", claim="Two words on the Butler scans: a legacy-OCR error that both models quoted and the flag accepted, and a name the expert transcription misspells.",
         reported="A: printed M. minuta, both models M. mituita, flagged; B: printed Fringilla montifringilla, transcription Fringilla nontifringilla; the gold records both readings and the scorer accepts either",
         num="", den="", data="Butler test pages 8992379 and 8992489", tier=PRE, freeze=F_MAIN,
         src="results/analysis_test_main/rq4_flags.csv; gold/gold_mentions_gloria_test.csv; gold/gold_changes_gloria.csv; src/score.py", script=S + "figures_data.py; " + S + "figures_plot.py", out=T + "figure_cases.json; studies/proxy-validity-audit/figures/paper_cases.pdf", cmd="python studies/proxy-validity-audit/scripts/figures_data.py && python studies/proxy-validity-audit/scripts/figures_plot.py (needs the two scans; see FIGURES.md)",
         limits="Two illustrations, not counts. The scan reading of panel B was recorded by the author in the gold column scan_text on 2026-11-19; the crops are from CC BY 3.0 scans.",
         checks=[("A flagged and wrong", lambda: int((lambda r: bool(r.flagged) and bool(r.agree) and r.outcome == "fp_value_wrong" and r.value == "M. mituita")(csv_("results/analysis_test_main/rq4_flags.csv").query("page_id == 8992379 and version == 'legacy' and condition == 'G1' and gold_text == 'M. minuta'").iloc[0])), 1, 0),
                 ("B scan_text", lambda: int((lambda r: r.scan_text == "Fringilla montifringilla" and r.text == "Fringilla nontifringilla")(csv_("gold/gold_mentions_gloria_test.csv").query("page_id == 8992489 and start == 81").iloc[0])), 1, 0)]),
    dict(id="P02", sec="6 Discussion", fig="Table 3", claim="Summary of what each audit found, as a compass and as a certificate; the audits do not share one pattern.",
         reported="four rows: median page CER, exact mention survival, the agreement flag, the reward and pass@1; agreement was not tested as a compass; the reward failed as both", num="", den="", data="this pipeline", tier="summary of the rows M04 to O12", freeze="none",
         src="rows M04, M05, M07, N01, N02, D01, D02, O03, O12 of this matrix", script="none", out="none", cmd="none",
         limits="A summary in words; each cell rests on the rows named. An earlier draft claimed one pattern across three 'promotions'; an independent review pointed out that the data do not show it, and the claim was withdrawn.", status="not a quantitative claim; nothing to check by script"),
    dict(id="S01", sec="3 Describing (sensitivity to annotation history)", fig="", claim="Sensitivity: removing the one test row added after the author discussed a page with an AI assistant.",
         reported="Butler recall moves by at most 0.008 and F1 by at most 0.004", num="value F1 on the gold without the row minus value F1 on the frozen gold: +0.002 (legacy), +0.004 (modern), +0.003 (expert); recall +0.004, +0.007, +0.008",
         den="gold mentions 136 instead of 137; predictions unchanged", data="Butler test pages; frozen extraction run re-scored with the frozen scorer on a gold variant held outside the repository", tier=EXP,
         freeze=D23 + "; FREEZE.json files are read, not changed", src="gold/gold_mentions_gloria_test.csv; gold/received/README.md; results/20261119-2052_claude-opus-5-5_test_batch/",
         script=S + "sensitivity_assisted_label.py", out=T + "sensitivity_assisted_label.csv", cmd=REPRO,
         limits="No model ever returned the removed value as one span, so no prediction changes from right to wrong; only the number of gold mentions changes. The flag, the six acceptance rules, the correlations and the threshold audit are identical. Reeve has no such row. Rows adjudicated on the assistant's recommendation were not varied: the recommendations were not kept.",
         checks=[(f"dF1 {v}", (lambda v=v: float(sens("frozen extraction", v, "value F1")[V1]) - float(sens("frozen extraction", v, "value F1")[V0])), e, 3)
                 for v, e in [("legacy", 0.002), ("modern_dots-mocr", 0.004), ("expert", 0.003)]] +
                [("max dR", lambda: max(float(sens("frozen extraction", v, "value recall")[V1]) - float(sens("frozen extraction", v, "value recall")[V0]) for v in ("legacy", "modern_dots-mocr", "expert")), 0.008, 3),
                 ("gold", lambda: sens("frozen extraction", "legacy", "gold mentions (tp + fn)")[V1], 136, 0),
                 ("flag errors same", lambda: int(sens(ACC, "2 pre-registered flag", "errors in accepted set")[V1] == sens(ACC, "2 pre-registered flag", "errors in accepted set")[V0]), 1, 0)]),
    dict(id="S02", sec="3 Describing (sensitivity to annotation history)", fig="", claim="Sensitivity: removing the two Butler test pages that the author discussed with an AI assistant.",
         reported="no version under 0.5% CER keeps under 90% of the 89 primary mentions there; five of eight keep under 90% of the 25 taxon-name mentions there (four with ligatures folded); flagged-set errors 27 of 87",
         num="passing versions under 90% of primary mentions: 0 of 8; under 90% of taxon-name mentions: 5 of 8", den="5 Butler test pages; 89 primary gold mentions; 25 taxon-name mentions; 24 OCR versions",
         data="Butler test pages without 8992643 and 8992644", tier=EXP, freeze=D23, src=T + "ocr_ladder_per_page.csv; results/ocr_ladder/mentions.csv; results/analysis_test_main/rq4_flags.csv",
         script=S + "sensitivity_assisted_label.py", out=T + "sensitivity_assisted_label.csv; " + T + "threshold_per_system.csv", cmd=REPRO,
         limits="TWO DENOMINATORS: '0 of 8 under 90%' is of 89 primary mentions; '5 of 8 under 90%' is of 25 taxon-name mentions (18 to 24 kept). They do not contradict each other. Removing two of seven pages confounds page composition with any effect of the discussion; by the labelling records the taxon labels on those pages were the author's own. It is one of the 21 leave-two-out subsets of N02.",
         checks=[("pass", lambda: sens("OCR ladder", "0.5% CER threshold audit", "versions with median page CER under 0.5%")[V2], 8, 0),
                 ("under 90 primary", lambda: sens("OCR ladder", "0.5% CER threshold audit", "of these, keeping under 90% of gold mentions")[V2], 0, 0),
                 ("under 90 taxon", lambda: sens("OCR ladder", "0.5% CER threshold audit", "passing versions keeping under 90% of taxon-name mentions")[V2], 5, 0),
                 ("primary den", lambda: sens("OCR ladder", "0.5% CER threshold audit", "denominator: primary gold mentions (five fields)")[V2], 89, 0),
                 ("taxon den", lambda: sens("OCR ladder", "0.5% CER threshold audit", "denominator: taxon-name mentions")[V2], 25, 0),
                 ("under 90 taxon folded", lambda: sens("OCR ladder", "0.5% CER threshold audit", "passing versions keeping under 90% of taxon-name mentions, ligatures folded")[V2], 4, 0),
                 ("flag err", lambda: sens(ACC, "2 pre-registered flag", "errors in accepted set")[V2], 27, 0), ("flag n", lambda: sens(ACC, "2 pre-registered flag", "accepted records")[V2], 87, 0)]),
    dict(id="X02", sec="6 Scope and limitations", fig="", claim="A memorisation probe found no restoration of fluent name substitutions.",
         reported="0 of 29", num="substituted names restored to the printed name: 0", den="29 substitutions, for each of three Claude models", data="16 test pages, expert text", tier=EXP_OLD,
         freeze=F_NONE.format("2026-11-20"), src="results/memorisation_probe/outcomes.csv", script="src/memorisation_probe.py", out="results/memorisation_probe/outcomes.csv", cmd=NOT_RERUN,
         limits="Limited evidence against verbatim recall under the tested conditions; prior exposure remains possible.",
         checks=[(f"{m}", (lambda m=m: len(csv_("results/memorisation_probe/outcomes.csv").query("kind == 'swap' and model == @m and outcome == 'restored'"))), 0, 0)
                 for m in ("claude-opus-5-5", "claude-fable-5-2", "claude-haiku-5-5")] +
                [("swaps", lambda: len(csv_("results/memorisation_probe/outcomes.csv").query("kind == 'swap' and model == 'claude-opus-5-5'")), 29, 0)]),
]

COLUMNS = ["claim_id", "paper_section", "figure_or_table", "scientific_claim", "reported_value", "numerator", "denominator",
           "dataset_split", "evidence_tier", "freeze_manifest", "source_data_path", "analysis_script", "output_file",
           "reproduction_command", "verification_status", "values_checked_by_script", "full_claim_review", "limitations"]

# The numeric check and the reading of the whole claim are different things. The first is done by this
# script. The second (is the denominator the one the sentence implies, is the comparison the one the
# data support, does the caption say what the figure shows) was done by reading, and is recorded as such.
REVIEW = ("wording, denominator, comparison and caption read against the source data by an AI assistant on 2026-12-23; "
          "the author stated on 2026-12-31 having read the final PDF and accepting its claims, and that changes may still follow")


def captions_covered() -> list[str]:
    """Every figure and table of the paper must be named by at least one claim."""
    import re
    src = ROOT / "submissions/aims2027/paper/main.tex"
    if not src.exists():
        # The source files of the submitted version are not in the public repository. Which figure and
        # table each claim belongs to is recorded in the column figure_or_table and was checked against
        # the manuscript before submission; without the source the check cannot be repeated here.
        return ["not applicable: manuscript source not in this repository"]
    tex = src.read_text(encoding="utf-8")
    names, n = [], {"figure": 0, "table": 0}
    for kind in re.findall(r"\\begin\{(figure|table)\}", tex):
        n[kind] += 1
        names.append(f"{kind.capitalize()} {n[kind]}")
    used = " ".join(c["fig"] for c in CLAIMS)
    missing = [x for x in names if x not in used]
    if missing:
        raise SystemExit(f"claim matrix: no claim covers {missing}")
    return names


def main() -> None:
    rows, failures, n_checks = [], [], 0
    for c in CLAIMS:
        checks = c.get("checks", [])
        for label, fn, expected, dec in checks:
            n_checks += 1
            got = fn()
            if abs(half_up(got, dec) - expected) > 1e-9:
                failures.append(f"{c['id']} {label}: file gives {got}, paper prints {expected}")
        if checks:
            status = RECOMPUTED if c["cmd"] in (REPRO, SELF) else READ
        else:
            status = c["status"]
        rows.append([c["id"], c["sec"], c["fig"], c["claim"], c["reported"], c["num"], c["den"], c["data"], c["tier"], c["freeze"],
                     c["src"], c["script"], c["out"], c["cmd"], status, len(checks), c.get("review", REVIEW), c["limits"]])
    if failures:
        raise SystemExit("claim matrix: mismatch between the paper and the committed files\n  " + "\n  ".join(failures))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)
    names = captions_covered()
    unchecked = [c["id"] for c in CLAIMS if not c.get("checks")]
    print(f"{len(CLAIMS)} claims, {n_checks} values checked against committed files, all match; "
          f"not checked by script: {', '.join(unchecked)}; captions covered: {', '.join(names)}")


if __name__ == "__main__":
    main()
