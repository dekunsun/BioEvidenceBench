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


C, P = "taxon checklist", "page taxon x locality pairs"
ANCHOR, VISION = "R4c_opusG1_dots_hocr_anchor", "R1_opus_V3_image"

# ---------------------------------------------------------------- the claims
# checks: list of (label, function returning a number, value printed in the paper, decimals printed)
CLAIMS = [
    dict(id="T01", sec="2 Testbed", fig="", claim="Size of the labelled set: mentions labelled by the author, and primary mentions on the test pages.",
         reported="607 mentions on 22 pages; test pages: 137 primary mentions in Butler (7 pages), 213 in Reeve (9 pages)",
         num="607 = 186 dev + 421 test rows (2 test rows with adjudication 'excluded' are dropped from 423)", den="22 pages = 6 dev + 16 test",
         data="Butler 1907 and Reeve 1849, dev and test pages", tier=PRE, freeze=F_MAIN,
         src="gold/gold_mentions_gloria.csv; gold/gold_mentions_gloria_test.csv; data/sample_split.csv; results/analysis_test_main/scores.csv",
         script="src/check_gold.py; src/analyze.py", out="results/analysis_test_main/scores.csv", cmd=SELF,
         limits="Counts are mentions, not unique names. One main labeller. The six dev pages are not blind to model output.",
         checks=[("dev+test rows", lambda: len(csv_("gold/gold_mentions_gloria.csv")) + (csv_("gold/gold_mentions_gloria_test.csv").adjudication != "excluded").sum(), 607, 0),
                 ("Butler primary", lambda: scores("Butler", "expert", "gold"), 137, 0), ("Reeve primary", lambda: scores("Reeve", "expert", "gold"), 213, 0),
                 ("Butler pages", lambda: scores("Butler", "expert", "pages"), 7, 0), ("Reeve pages", lambda: scores("Reeve", "expert", "pages"), 9, 0)]),
    dict(id="T02", sec="2 Testbed; 6 Discussion", fig="", claim="Agreement with a second labeller on five test pages.",
         reported="0.90 exact spans, 0.95 overlap, 0.75 locality spans (the five pages together)",
         num="2 x matched spans: 141 exact, 149 overlapping; locality 23 exact", den="spans of both labellers: 158 + 156; locality 30 + 31",
         data="5 test pages (2 Butler, 3 Reeve), counted together", tier=PRE, freeze=F_MAIN,
         src="results/agreement_independent/agreement.csv; gold/gold_mentions_friend.csv", script="src/agreement.py",
         out="results/agreement_independent/agreement.csv", cmd=SELF,
         limits="The only figure in the paper that is counted across both books. Per book, locality exact agreement is 0.96 (Butler) and 0.59 (Reeve). The second labeller was instructed to work without an AI assistant; compliance is not recorded.",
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
         out="results/analysis_test_main/comparisons.csv", cmd=NOT_RERUN, limits="Nine pages.",
         checks=[("gain", lambda: comp("modern OCR vs legacy OCR")["diff"], 0.34, 2), ("lo", lambda: comp("modern OCR vs legacy OCR")["lo"], 0.25, 2),
                 ("hi", lambda: comp("modern OCR vs legacy OCR")["hi"], 0.46, 2), ("gain2", lambda: comp("expert vs modern OCR")["diff"], 0.005, 3),
                 ("lo2", lambda: comp("expert vs modern OCR")["lo"], -0.015, 3), ("hi2", lambda: comp("expert vs modern OCR")["hi"], 0.03, 2)]),
    dict(id="M03", sec="Abstract; 3 Describing", fig="Figure 1", claim="Number of OCR versions of the test pages run through the frozen extraction condition.",
         reported="24 per book (22 public leaderboard outputs, one commercial OCR, the legacy OCR)", num="24", den="",
         data="16 test pages", tier=EXP_OLD, freeze=F_NONE.format("2026-11-20"), src="results/ocr_ladder/downstream.csv; results/ocr_ladder/ocr_models.csv",
         script="src/ocr_ladder.py; src/ocr_ladder_downstream.py", out=T + "ocr_ladder_per_page.csv", cmd=REPRO,
         limits="The 24 versions share the same pages, so they are not independent observations.",
         checks=[("versions", lambda: csv_(T + "ocr_ladder_per_page.csv").groupby("book").ocr.nunique().min(), 24, 0),
                 ("versions max", lambda: csv_(T + "ocr_ladder_per_page.csv").groupby("book").ocr.nunique().max(), 24, 0)]),
    dict(id="M04", sec="Abstract; 3 Describing", fig="Figure 1", claim="Rank correlation of extraction F1 with median page CER across OCR versions (compass reading).",
         reported="Butler -0.11 [-0.58, 0.04]; Reeve -0.61 [-0.68, 0.03]", num="Spearman rho over 24 versions", den="page bootstrap, 2,000 draws of 7 / 9 pages",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"),
         src="results/ocr_ladder/*.csv; results/review_signals/predictions.csv", script=S + "ocr_ladder_intervals.py", out=T + "ocr_ladder_intervals.csv", cmd=REPRO,
         limits="Both intervals include zero. 7 and 9 pages. Point estimates were reported before this paper; the intervals are new. An earlier draft printed the Reeve interval as [-0.69, 0.04], from values already rounded to three decimals; corrected on 2026-12-23.",
         checks=[(f"{b} {c}", (lambda b=b, c=c, s=s: s * ladder().loc[(b, "rho(F1, -page CER)"), c]), e, 2) for b, c, s, e in
                 [("Butler", "point", -1, -0.11), ("Butler", "ci_hi", -1, -0.58), ("Butler", "ci_lo", -1, 0.04),
                  ("Reeve", "point", -1, -0.61), ("Reeve", "ci_hi", -1, -0.68), ("Reeve", "ci_lo", -1, 0.03)]]),
    dict(id="M05", sec="Abstract; 3 Describing", fig="Figure 1", claim="Rank correlation of extraction F1 with the share of gold mentions intact after OCR.",
         reported="Butler 0.96 [0.83, 0.98]; Reeve 1.00 [0.98, 1.00]", num="Spearman rho over 24 versions", den="page bootstrap, 2,000 draws",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="results/ocr_ladder/*.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "ocr_ladder_intervals.csv", cmd=REPRO,
         limits="Partly definitional: under verbatim extraction a mention broken by OCR cannot be scored correct. Needs gold labels.",
         checks=[(f"{b} {c}", (lambda b=b, c=c: ladder().loc[(b, "rho(F1, preservation)"), c]), e, 2) for b, c, e in
                 [("Butler", "point", 0.96), ("Butler", "ci_lo", 0.83), ("Butler", "ci_hi", 0.98), ("Reeve", "point", 1.00), ("Reeve", "ci_lo", 0.98), ("Reeve", "ci_hi", 1.00)]]),
    dict(id="M06", sec="3 Describing", fig="", claim="Paired difference between the two rank correlations, and its range when each test page is dropped in turn.",
         reported="Butler 0.84 [0.34, 0.97], leave-one-out 0.59 to 0.87; Reeve 0.38 [0.31, 1.03], leave-one-out 0.40 to 0.55",
         num="rho(F1, preservation) - rho(F1, -CER)", den="same bootstrap draws; 7 / 9 leave-one-out fits", data="test pages, per book", tier=EXP,
         freeze=F_NONE.format("2026-12-22"), src="results/ocr_ladder/*.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "ocr_ladder_intervals.csv; " + T + "ocr_ladder_leave_one_page_out.csv", cmd=REPRO,
         limits="The Reeve interval's upper end exceeds 1 because a difference of two correlations is not bounded by 1. Leave-one-out was suggested by an outside review after a first draft.",
         checks=[("B diff", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "point"], 0.84, 2),
                 ("B lo", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "ci_lo"], 0.34, 2),
                 ("B hi", lambda: ladder().loc[("Butler", "difference (preservation - (-CER))"), "ci_hi"], 0.97, 2),
                 ("R diff", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "point"], 0.38, 2),
                 ("R lo", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "ci_lo"], 0.31, 2),
                 ("R hi", lambda: ladder().loc[("Reeve", "difference (preservation - (-CER))"), "ci_hi"], 1.03, 2)] +
                [(f"{b} lopo {f}", (lambda b=b, f=f: getattr(csv_(T + "ocr_ladder_leave_one_page_out.csv").query("book == @b").difference, f)()), e, 2)
                 for b, f, e in [("Butler", "min", 0.59), ("Butler", "max", 0.87), ("Reeve", "min", 0.40), ("Reeve", "max", 0.55)]]),
    dict(id="M07", sec="Abstract; 3 Describing", fig="Table 2; Figure 1 (dashed lines)", claim="CER threshold as an acceptance test in Butler: versions passing 0.5% and how many of them keep under 90% of gold mentions.",
         reported="4 pass; 3 keep under 90% (85-92% across the four); the threshold rejects 11 of the 12 versions that keep 90%",
         num="3 passing versions under 90%; 11 adequate versions rejected", den="4 passing versions; 12 versions that keep 90%", data="Butler test pages, 24 OCR versions",
         tier=EXP, freeze=F_NONE.format("2026-12-22"), src="results/ocr_ladder/pages.csv; results/ocr_ladder/mentions.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "cer_threshold_audit.csv", cmd=REPRO, limits="Thresholds and targets are illustrative, written down before the audit was run; not validated in a deployment. Counts only.",
         checks=[("pass", lambda: thr("Butler", 0.005).passing, 4, 0), ("under 90", lambda: thr("Butler", 0.005).passing_below_90, 3, 0),
                 ("min", lambda: thr("Butler", 0.005).preservation_min, 0.85, 2), ("max", lambda: thr("Butler", 0.005).preservation_max, 0.92, 2),
                 ("rejected", lambda: thr("Butler", 0.005).meeting_90_rejected, 11, 0), ("adequate", lambda: thr("Butler", 0.005).meeting_90_total, 12, 0)]),
    dict(id="M08", sec="Abstract; 3 Describing; 6 Discussion", fig="", claim="Taxon-name mentions kept by the four Butler versions that pass a 0.5% CER threshold.",
         reported="23 to 33 of 43 taxon-name mentions (53-77%); 'loses a quarter to a half'", num="23 (lowest version) to 33 (highest version) mentions intact",
         den="43 taxon-name MENTIONS on the 7 Butler test pages (29 unique names; the claim is about mentions)", data="Butler test pages", tier=EXP,
         freeze=F_NONE.format("2026-12-22"), src="results/ocr_ladder/mentions.csv; gold/gold_mentions_gloria_test.csv", script=S + "ocr_ladder_intervals.py",
         out=T + "cer_threshold_audit.csv", cmd=REPRO,
         limits="Mentions, not unique names: five names repeat (two subfamily names six times each). 23/43 is 53.5%; an earlier draft printed 54%, corrected on 2026-12-23.",
         checks=[("range", lambda: 1 if thr("Butler", 0.005).taxon_intact_range == "23-33 of 43" else 0, 1, 0), ("low share", lambda: 100 * 23 / 43, 53, 0),
                 ("high share", lambda: 100 * 33 / 43, 77, 0), ("mentions", lambda: butler_taxa()[0], 43, 0), ("unique names", lambda: butler_taxa()[1], 29, 0)]),
    dict(id="M08b", sec="6 Limitations (9)", fig="", claim="With ligatures folded, the four passing Butler versions keep more taxon-name mentions; most names lost are repeated family headings printed with a ligature.",
         reported="29 to 33 of 43 with ligatures folded", num="taxon-name mentions intact after folding ligatures and glyph variants: 29 (lowest version) to 33", den="43 taxon-name mentions on the 7 Butler test pages",
         data="Butler test pages", tier=EXP, freeze=F_NONE.format("2026-12-23"), src="results/ocr_ladder/mentions.csv (column preserved_folded)", script=S + "sensitivity_assisted_label.py",
         out=T + "sensitivity_assisted_label.csv", cmd=REPRO,
         limits="'Mostly repeated family headings' is a reading of the lost mentions of one version (for example TURDIDAE for TURDIDÆ, six times each on two pages); it was not counted for all four. Whether a ligature read as two letters is a loss depends on the use; under verbatim scoring it is.",
         checks=[("folded", lambda: int(sens("OCR ladder", "0.5% CER threshold audit", "taxon-name mentions kept, ligatures and glyph variants folded")[V0] == "29-33 of 43"), 1, 0)]),
    dict(id="M09", sec="3 Describing", fig="Table 2", claim="CER thresholds in Reeve, and the other rows of the threshold table.",
         reported="Reeve: no version under 1%, 13 keep 90%; at 2%: 12 pass, 4 under 90%, 5 of 13 adequate rejected. Butler <1%: 10 pass, 5 under 90%, 7 of 12 rejected; <2%: 18, 7, 1 of 12. No version under 0.25% in either book",
         num="see reported value", den="24 versions per book", data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"),
         src="results/ocr_ladder/pages.csv; results/ocr_ladder/mentions.csv", script=S + "ocr_ladder_intervals.py", out=T + "cer_threshold_audit.csv", cmd=REPRO,
         limits="Illustrative thresholds; counts only.",
         checks=[("R<1 pass", lambda: thr("Reeve", 0.01).passing, 0, 0), ("R adequate", lambda: thr("Reeve", 0.01).meeting_90_total, 13, 0),
                 ("R<2 pass", lambda: thr("Reeve", 0.02).passing, 12, 0), ("R<2 under", lambda: thr("Reeve", 0.02).passing_below_90, 4, 0),
                 ("R<2 rej", lambda: thr("Reeve", 0.02).meeting_90_rejected, 5, 0), ("R<2 min", lambda: thr("Reeve", 0.02).preservation_min, 0.85, 2),
                 ("B<1 pass", lambda: thr("Butler", 0.01).passing, 10, 0), ("B<1 under", lambda: thr("Butler", 0.01).passing_below_90, 5, 0),
                 ("B<1 rej", lambda: thr("Butler", 0.01).meeting_90_rejected, 7, 0), ("B<2 pass", lambda: thr("Butler", 0.02).passing, 18, 0),
                 ("B<2 under", lambda: thr("Butler", 0.02).passing_below_90, 7, 0), ("B<2 rej", lambda: thr("Butler", 0.02).meeting_90_rejected, 1, 0),
                 ("B<2 min", lambda: thr("Butler", 0.02).preservation_min, 0.70, 2), ("B<.25", lambda: thr("Butler", 0.0025).passing, 0, 0),
                 ("R<.25", lambda: thr("Reeve", 0.0025).passing, 0, 0)]),
    dict(id="M10", sec="3 Describing", fig="", claim="Extraction adds almost no loss beyond OCR: gap between mention survival and value recall across OCR versions.",
         reported="survival minus recall: median 0.025 in Butler (-0.007 to 0.044), 0.010 in Reeve (-0.005 to 0.019)",
         num="share of gold mentions intact minus value recall, per OCR version", den="24 versions per book", data="test pages, per book", tier=EXP_OLD,
         freeze=F_NONE.format("2026-11-20"), src="results/ocr_ladder/downstream.csv", script="src/ocr_ladder_downstream.py", out="results/ocr_ladder/downstream.csv", cmd=SELF,
         limits="An earlier draft printed this as 'recall minus survival, median +0.014', which had the sign reversed and counted both books together; corrected on 2026-12-23.",
         checks=[("B med", lambda: surv_minus_recall("Butler")[0], 0.025, 3), ("B min", lambda: surv_minus_recall("Butler")[1], -0.007, 3),
                 ("B max", lambda: surv_minus_recall("Butler")[2], 0.044, 3), ("R med", lambda: surv_minus_recall("Reeve")[0], 0.010, 3),
                 ("R min", lambda: surv_minus_recall("Reeve")[1], -0.005, 3), ("R max", lambda: surv_minus_recall("Reeve")[2], 0.019, 3)]),
    dict(id="M11", sec="3 Describing", fig="", claim="When the model may repair what it reads, legacy-OCR F1 exceeds mention survival.",
         reported="F1 0.96 / 0.91 against survival 0.61 / 0.66 (Butler / Reeve)", num="value F1 of the repair condition", den="137 / 213 gold mentions",
         data="test pages, per book", tier=EXP_OLD, freeze=F_NONE.format("2026-11-20"),
         src="results/exploratory_conditions/position_scores.csv; results/ocr_ladder/downstream.csv", script="src/run_exploratory.py --score",
         out="results/exploratory_conditions/position_scores.csv", cmd=NOT_RERUN, limits="A separate exploratory condition, not the frozen one.",
         checks=[("B F1", lambda: row(csv_("results/exploratory_conditions/position_scores.csv"), condition="G2 · legacy", book="Butler").value_F1, 0.96, 2),
                 ("R F1", lambda: row(csv_("results/exploratory_conditions/position_scores.csv"), condition="G2 · legacy", book="Reeve").value_F1, 0.91, 2),
                 ("B surv", lambda: row(csv_("results/ocr_ladder/downstream.csv"), ocr="legacy (BHL)", book="Butler").preserved, 0.61, 2),
                 ("R surv", lambda: row(csv_("results/ocr_ladder/downstream.csv"), ocr="legacy (BHL)", book="Reeve").preserved, 0.66, 2)]),
    dict(id="M12", sec="3 Describing", fig="", claim="Share of repaired values that became confident wrong readings.",
         reported="'some of the values it changes' (the technical report says about one in twelve)", num="not stored", den="not stored", data="test pages, legacy OCR, repair condition", tier=EXP_OLD, freeze=F_NONE.format("2026-11-20"),
         src="docs/results.md ('92% of the legacy values it changed became right'); docs/preprint.md ('about one in twelve')", script="src/run_exploratory.py",
         out="prose only", cmd="none", limits="No committed table holds the numerator or the denominator, so the paper no longer prints a percentage (an earlier draft printed 'about 8%').", status=ARTIFACT + "; prose only"),
    dict(id="M13", sec="3 Describing", fig="Table 3", claim="Classical Chinese manuscript: ordering three OCR systems by names intact equals ordering them by F1 (hypothesis H2).",
         reported="names intact 0.93, 0.73, 0.71; F1 0.88, 0.72, 0.67", num="names intact: 167, 131, 128", den="180 gold values (183 gold mentions, 3 awaiting an expert)",
         data="Bencao gangmu, 8 test half-leaves", tier=LCK, freeze=F_BENCAO, src="results/bencao_test/ocr_to_extraction_p2.csv; results/bencao_test/hypotheses.csv",
         script="src/bencao_test_run.py report", out="results/bencao_test/", cmd=NOT_RERUN, limits="A descriptive comparison of three systems.",
         checks=[(f"{t} {c}", (lambda t=t, c=c: row(csv_("results/bencao_test/ocr_to_extraction_p2.csv"), text=t)[c]), e, 2) for t, c, e in
                 [("claude_opus", "share", 0.93), ("paddleocr", "share", 0.73), ("claude_haiku", "share", 0.71),
                  ("claude_opus", "ALL_PRIMARY_value_f1", 0.88), ("paddleocr", "ALL_PRIMARY_value_f1", 0.72), ("claude_haiku", "ALL_PRIMARY_value_f1", 0.67)]] +
                [("gold rows", lambda: len(csv_("gold/gold_mentions_bencao_gloria_test.csv")), 183, 0)]),
    dict(id="M14", sec="3 Describing", fig="Table 3", claim="Classical Chinese manuscript: the five frozen hypotheses and their verdicts.",
         reported="H1 F1 0.943 [0.907, 0.978], not falsified; H3 2.2 points, H4 0.19 against 0.18 and 31 against 13, H5 up to 4 of 187 (2.1%): falsified; three of five falsified",
         num="H5: 4 invalid quotes", den="H5: 187 quotes", data="Bencao gangmu, 8 test half-leaves", tier=LCK, freeze=F_BENCAO,
         src="results/bencao_test/hypotheses.csv; value_f1_bootstrap_p2.csv; invalid_evidence.csv", script="src/bencao_test_run.py report", out="results/bencao_test/", cmd=NOT_RERUN,
         limits="Scored once. H3 and H4 observed values are read from the hypothesis table's text.",
         checks=[("H1", lambda: row(csv_("results/bencao_test/value_f1_bootstrap_p2.csv"), text="verified_plain").value_f1, 0.943, 3),
                 ("H1 lo", lambda: row(csv_("results/bencao_test/value_f1_bootstrap_p2.csv"), text="verified_plain").ci_low, 0.907, 3),
                 ("H1 hi", lambda: row(csv_("results/bencao_test/value_f1_bootstrap_p2.csv"), text="verified_plain").ci_high, 0.978, 3),
                 ("H5 n", lambda: row(csv_("results/bencao_test/invalid_evidence.csv"), text="claude_haiku").invalid, 4, 0),
                 ("H5 d", lambda: row(csv_("results/bencao_test/invalid_evidence.csv"), text="claude_haiku").quotes, 187, 0),
                 ("falsified", lambda: (csv_("results/bencao_test/hypotheses.csv").verdict == "falsified").sum(), 3, 0),
                 ("H3 text", lambda: int("2.2 points" in row(csv_("results/bencao_test/hypotheses.csv"), hypothesis="H3").observed), 1, 0)]),
    dict(id="M15", sec="3 Describing", fig="", claim="Linking: names lost by a GBIF name look-up after correct extraction (Butler).",
         reported="14 of 34 gold-resolved names lost at linking, none before it; difference 0.41 [0.25, 0.60]; an exploratory LLM linker raised link recall from 0.59 to 0.91",
         num="14 lost at linking; 20 and 31 correct links", den="34 gold-resolved names", data="7 Butler test pages, expert text", tier=PRE + " (look-up); " + EXP_OLD + " (LLM linker)",
         freeze=F_MAIN, src="results/linking_test/summary.csv; results/linking_variants/summary.csv", script="src/link_taxa.py; src/link_variants.py",
         out="results/linking_test/summary.csv", cmd=NOT_RERUN,
         limits="The pre-registered look-up first expands an abbreviated genus from the page; the strictly name-only variant loses 17 of 34. A GBIF match is a signal, not proof.",
         checks=[("lost", lambda: link().lost_at_linking, 14, 0), ("resolved", lambda: link().gold_resolved, 34, 0), ("before", lambda: link().lost_before_linking, 0, 0),
                 ("diff", lambda: link().linking_minus_earlier_loss, 0.41, 2), ("lo", lambda: link().loss_diff_lo, 0.25, 2), ("hi", lambda: link().loss_diff_hi, 0.60, 2),
                 ("recall", lambda: link().link_recall, 0.59, 2),
                 ("llm", lambda: row(csv_("results/linking_variants/summary.csv"), run="20261119-2052_claude-opus-5-5_test_batch", version="expert", linker="llm").link_recall, 0.91, 2)]),
    dict(id="D01", sec="Abstract; 4 Deciding", fig="Figure 2 (rule 2)", claim="Coverage of the pre-registered agreement flag on legacy OCR.",
         reported="130 of 131 records in Butler, 211 of 213 in Reeve ('about 99%'); 1 and 2 records unflagged, under the pre-registered minimum of 10, so the verdict is 'too few to compare'",
         num="flagged records: 130; 211", den="records extracted from legacy OCR: 131; 213", data="test pages, legacy OCR, per book", tier=PRE, freeze=F_MAIN,
         src="results/analysis_test_main/rq4_summary.csv; rq4_flags.csv; PREREGISTRATION.md; src/analysis.py (MIN_UNFLAGGED)", script="src/analyze.py",
         out="results/analysis_test_main/rq4_summary.csv", cmd=NOT_RERUN,
         limits="Agreement here means the second model (Gemini 4 Carbon) extracted an OVERLAPPING SPAN of the same field, with the quote and type checks passing. It is not agreement on the exact value; that stricter rule is rule 3 of D03.",
         checks=[("B flagged", lambda: rq4("Butler").flagged, 130, 0), ("B n", lambda: rq4("Butler").predictions, 131, 0), ("R flagged", lambda: rq4("Reeve").flagged, 211, 0),
                 ("R n", lambda: rq4("Reeve").predictions, 213, 0), ("B unfl", lambda: rq4("Butler").unflagged, 1, 0), ("R unfl", lambda: rq4("Reeve").unflagged, 2, 0),
                 ("B share", lambda: 100 * rq4("Butler").flagged / rq4("Butler").predictions, 99, 0), ("R share", lambda: 100 * rq4("Reeve").flagged / rq4("Reeve").predictions, 99, 0),
                 ("verdict", lambda: int(rq4("Butler").verdict == rq4("Reeve").verdict == "too few to compare"), 1, 0)]),
    dict(id="D02", sec="Abstract; 4 Deciding", fig="Figure 2 (rule 2)", claim="Errors inside the set flagged 'proposed auto-accept' on legacy OCR.",
         reported="50 errors among 130 flagged records in Butler (38.5%); 75 among 211 in Reeve (35.5%)", num="flagged records scored wrong at value level: 50; 75",
         den="flagged records: 130; 211", data="test pages, legacy OCR, per book", tier=PRE, freeze=F_MAIN, src="results/analysis_test_main/rq4_summary.csv", script="src/analyze.py",
         out="results/analysis_test_main/rq4_summary.csv", cmd=NOT_RERUN, limits="Two separate counts, one per book; never to be read as '50 of 75'. Shadow evaluation: nothing skipped review.",
         checks=[("B err", lambda: rq4("Butler").errors_in_flagged_set, 50, 0), ("R err", lambda: rq4("Reeve").errors_in_flagged_set, 75, 0),
                 ("B %", lambda: 100 * rq4("Butler").errors_in_flagged_set / rq4("Butler").flagged, 38.5, 1), ("R %", lambda: 100 * rq4("Reeve").errors_in_flagged_set / rq4("Reeve").flagged, 35.5, 1),
                 ("study B", lambda: cross("Butler", "rq4_flag").errors_accepted, 50, 0), ("study R", lambda: cross("Reeve", "rq4_flag").errors_accepted, 75, 0)]),
    dict(id="D03", sec="4 Deciding", fig="Figure 2", claim="Errors left in the accepted set under six acceptance rules, with the primary extraction fixed.",
         reported="Butler: 51 of 131; 50 of 130; 46 of 126; 5 of 85; 2 of 82; 2 of 82. Reeve: 77 of 213; 75 of 211; 75 of 211; 15 of 151; 14 of 150; 13 of 149. Referred: 0, 1, 5, 46, 49, 49 and 0, 2, 2, 62, 63, 64",
         num="accepted records scored wrong at value level", den="accepted records under each rule", data="test pages, legacy OCR, per book", tier=EXP + " (rules 1 and 2 are pre-registered counts)",
         freeze=F_NONE.format("2026-12-22"), src="results/analysis_test_main/rq4_flags.csv; second-model test_mentions.csv of runs 20261119-2052_gemini-4-carbon_test_sync and 20261120-0729_explore_V1_gemini-4-carbon",
         script=S + "cross_representation.py", out=T + "cross_representation.csv", cmd=REPRO,
         limits="Rules 3 to 6 require the SAME VALUE from the second reading (stricter than the pre-registered flag, which requires an overlapping span). Modern OCR improves the input as well as changing the representation.",
         checks=[(f"{b} {s} {c}", (lambda b=b, s=s, c=c: cross(b, s)[c]), e, 0) for b, vals in
                 [("Butler", [("direct", 51, 131, 0), ("rq4_flag", 50, 130, 1), ("second_same", 46, 126, 5), ("lookup_modern", 5, 85, 46), ("second_modern", 2, 82, 49), ("second_image", 2, 82, 49)]),
                  ("Reeve", [("direct", 77, 213, 0), ("rq4_flag", 75, 211, 2), ("second_same", 75, 211, 2), ("lookup_modern", 15, 151, 62), ("second_modern", 14, 150, 63), ("second_image", 13, 149, 64)])]
                 for s, er, ac, rf in vals for c, e in [("errors_accepted", er), ("accepted", ac), ("referred", rf)]]),
    dict(id="D04", sec="4 Deciding", fig="", claim="Change in the accepted-set error rate when the second model reads modern OCR instead of the same legacy OCR.",
         reported="-34.1 points [-47.5, -22.4] in Butler; -26.2 [-35.9, -17.1] in Reeve", num="difference of accepted-set error rates, percentage points", den="paired page bootstrap, 5,000 draws",
         data="test pages, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D03", script=S + "cross_representation.py", out=T + "cross_representation_differences.csv", cmd=REPRO,
         limits="Not a test of statistical independence; the check and the scorer both compare strings.",
         checks=[("B", lambda: diff("Butler", "second_same", "second_modern").diff_error_rate_pp, -34.1, 1), ("B lo", lambda: diff("Butler", "second_same", "second_modern").ci_lo_pp, -47.5, 1),
                 ("B hi", lambda: diff("Butler", "second_same", "second_modern").ci_hi_pp, -22.4, 1), ("R", lambda: diff("Reeve", "second_same", "second_modern").diff_error_rate_pp, -26.2, 1),
                 ("R lo", lambda: diff("Reeve", "second_same", "second_modern").ci_lo_pp, -35.9, 1), ("R hi", lambda: diff("Reeve", "second_same", "second_modern").ci_hi_pp, -17.1, 1)]),
    dict(id="D05", sec="Abstract; 4 Deciding", fig="", claim="Share of the error reduction achieved by a second model reading modern OCR that a look-up with no model also achieves.",
         reported="93% in Butler (41 of 44 errors); 98% in Reeve (60 of 61)",
         num="errors removed by the look-up, relative to the same-OCR second model: 46 - 5 = 41; 75 - 15 = 60",
         den="errors removed by the second model reading modern OCR, relative to the same baseline: 46 - 2 = 44; 75 - 14 = 61",
         data="test pages, legacy OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src=T + "cross_representation.csv", script=S + "cross_representation.py",
         out=T + "cross_representation.csv", cmd=REPRO,
         limits="The baseline of the comparison is rule 3 (second model on the same legacy OCR, same value), not 'no check'. The share is of a reduction in error COUNTS inside accepted sets of different sizes; errors are kept out of the accepted set, not repaired.",
         checks=[("B num", lambda: cross("Butler", "second_same").errors_accepted - cross("Butler", "lookup_modern").errors_accepted, 41, 0),
                 ("B den", lambda: cross("Butler", "second_same").errors_accepted - cross("Butler", "second_modern").errors_accepted, 44, 0),
                 ("R num", lambda: cross("Reeve", "second_same").errors_accepted - cross("Reeve", "lookup_modern").errors_accepted, 60, 0),
                 ("R den", lambda: cross("Reeve", "second_same").errors_accepted - cross("Reeve", "second_modern").errors_accepted, 61, 0),
                 ("B %", lambda: 100 * 41 / 44, 93, 0), ("R %", lambda: 100 * 60 / 61, 98, 0)]),
    dict(id="D06", sec="4 Deciding", fig="Figure 2", claim="Records referred by the cross-representation check were all value-level errors, but few were in the wrong place.",
         reported="0 of 49 (Butler) and 5 of 63 (Reeve) referred records were in the wrong place; all referred records were value errors", num="referred records scored wrong for position: 0; 5",
         den="records referred by the second model reading modern OCR: 49; 63", data="test pages, legacy OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D03",
         script=S + "cross_representation.py", out=T + "cross_representation.csv", cmd=REPRO, limits="Shows that the check and the scorer are coupled through string comparison.",
         checks=[("B wp", lambda: cross("Butler", "second_modern").referred_wrong_place, 0, 0), ("R wp", lambda: cross("Reeve", "second_modern").referred_wrong_place, 5, 0),
                 ("all errors", lambda: int((csv_(T + "cross_representation.csv").query("primary_text == 'legacy'").eval("referred == errors_referred")).all()), 1, 0)]),
    dict(id="D07", sec="4 Deciding", fig="", claim="When extraction starts from modern OCR, a second model reading the page image changes the accepted-set error rate little.",
         reported="error rate 4.4% and 2.8%; change -1.4 points [-3.4, 0.0] and -0.9 [-2.8, 0.0]", num="errors with no check: 6; 6", den="records extracted from modern OCR: 136; 215",
         data="test pages, modern OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D03", script=S + "cross_representation.py",
         out=T + "cross_representation.csv; " + T + "cross_representation_differences.csv", cmd=REPRO,
         limits="The Reeve interval's upper end is +0.01 before rounding. 4.4% and 2.8% are for 'always accept'; under the pre-registered flag Reeve is 5 of 213.",
         checks=[("B rate", lambda: 100 * cross("Butler", "direct", "modern_dots-mocr").error_rate_accepted, 4.4, 1), ("R rate", lambda: 100 * cross("Reeve", "direct", "modern_dots-mocr").error_rate_accepted, 2.8, 1),
                 ("B d", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").diff_error_rate_pp, -1.4, 1), ("B lo", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").ci_lo_pp, -3.4, 1),
                 ("R d", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").diff_error_rate_pp, -0.9, 1), ("R lo", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").ci_lo_pp, -2.8, 1),
                 ("B hi", lambda: diff("Butler", "direct", "second_image", "modern_dots-mocr").ci_hi_pp, 0.0, 1), ("R hi", lambda: diff("Reeve", "direct", "second_image", "modern_dots-mocr").ci_hi_pp, 0.0, 1)]),
    dict(id="D08", sec="4 Deciding", fig="Figure 2 (grey lines)", claim="Errors found with a fixed budget of 30 reviews under different routing rules.",
         reported="same-OCR second model 14 / 12; random 12 / 11; error-risk order 25 / 27; each cross-representation check 30 / 30 (Butler / Reeve)",
         num="expected errors among 30 reviewed records", den="30 SIMULATED reviews out of 131 / 213 records", data="test pages, legacy OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"),
         src="as D03; results/review_signals/predictions.csv (risk order)", script=S + "cross_representation.py", out=T + "matched_review_budget.csv", cmd=REPRO,
         limits="Simulated review counts, not curator working time. Random and rule-based routing are closed-form expectations. The risk weights were set by hand after the test outputs had been seen. Suggested by an outside review.",
         checks=[("B same", lambda: budget("Butler").second_same, 14, 0), ("R same", lambda: budget("Reeve").second_same, 12, 0), ("B rand", lambda: budget("Butler").random_routing, 12, 0),
                 ("R rand", lambda: budget("Reeve").random_routing, 11, 0), ("B risk", lambda: budget("Butler").error_risk_order, 25, 0), ("R risk", lambda: budget("Reeve").error_risk_order, 27, 0),
                 ("B x", lambda: budget("Butler").second_modern, 30, 0), ("R x", lambda: budget("Reeve").lookup_modern, 30, 0)]),
    dict(id="D09", sec="4 Deciding", fig="", claim="Pointing at the page: positions borrowed from legacy OCR word boxes through the verbatim quote against boxes drawn by a vision model.",
         reported="right for 93% (Butler) and 98% (Reeve) of the values they placed, against 63% and 25% for boxes drawn by a vision model",
         num="boxes with IoU of at least 0.5 against the hand-drawn box", den="correctly extracted values that received a box (the anchor route places 88% of values across both books; the vision model boxes all)",
         data="16 test pages, 350 mentions with hand-drawn boxes, per book", tier=EXP_OLD, freeze="data/level3/FREEZE_level3.json (plan, scorer and gold boxes frozen before the routes ran; the study itself is logged as exploratory, 2026-11-27 and 2026-12-01)",
         src="results/level3_anchor/test_controlled_boxes.csv; gold/gold_boxes_gloria_test.csv", script="src/level3_score.py run", out="results/level3_anchor/test_controlled_boxes.csv", cmd=NOT_RERUN,
         limits="Among boxed values only. An earlier draft printed 96% and 40%, counted across both books; replaced by per-book figures on 2026-12-23.",
         checks=[("B anchor", lambda: 100 * level3("Butler", ANCHOR).strict_hit_among_boxed, 93, 0), ("R anchor", lambda: 100 * level3("Reeve", ANCHOR).strict_hit_among_boxed, 98, 0),
                 ("B vision", lambda: 100 * level3("Butler", VISION).strict_hit_among_boxed, 63, 0), ("R vision", lambda: 100 * level3("Reeve", VISION).strict_hit_among_boxed, 25, 0),
                 ("coverage", lambda: 100 * level3("both", ANCHOR).coverage, 88, 0)]),
    dict(id="D10", sec="4 Deciding", fig="Figure 3", claim="Simulated reviews needed to close 90% of the gap, for seven review orders and two goals.",
         reported="checklist: random 119 / 192, risk 46 / 44, field 32 / 70, field-then-risk 29 / 37, dynamic 29 / 36; pairs: 120 / 196, 70 / 105, 77 / 90, 47 / 63, no fan-out 43 / 52, no repeat discount 38 / 53, dynamic 38 / 47 (Butler / Reeve)",
         num="first number of reviews at which the downstream score reaches 90% of the way from unreviewed to fully reviewed", den="131 / 213 records", data="test pages, legacy OCR, per book",
         tier=EXP + " (random, risk and dynamic orders were reported before; field orders and ablations are new)", freeze=F_NONE.format("2026-12-08 and 2026-12-22"),
         src="results/review_signals/predictions.csv; gold/gold_mentions_gloria_test.csv", script=S + "review_baselines.py; src/goal_oriented_review_replay.py", out=T + "review_baselines.csv", cmd=REPRO,
         limits="SIMULATED review counts: the truth is revealed when a record is 'reviewed'. Not curator working time, and no person reviewed anything in this replay. Risk weights were set by hand after the test outputs had been seen.",
         checks=[(f"{b} {t} {c}", (lambda b=b, t=t, c=c: rb(b, t)[c]), e, 0) for b, t, vals in
                 [("Butler", C, dict(k90_random=119, k90_error_risk=46, k90_field_only=32, k90_field_risk=29, k90_goal_directed=29)),
                  ("Reeve", C, dict(k90_random=192, k90_error_risk=44, k90_field_only=70, k90_field_risk=37, k90_goal_directed=36)),
                  ("Butler", P, dict(k90_random=120, k90_error_risk=70, k90_field_only=77, k90_field_risk=47, k90_no_fanout=43, k90_no_dedup=38, k90_goal_directed=38)),
                  ("Reeve", P, dict(k90_random=196, k90_error_risk=105, k90_field_only=90, k90_field_risk=63, k90_no_fanout=52, k90_no_dedup=53, k90_goal_directed=47))]
                 for c, e in vals.items()]),
    dict(id="D11", sec="4 Deciding", fig="", claim="In a third track the dynamic queue did worse than ranking by the linker's own confidence.",
         reported="20 against 18 reviews, ordering 24 name links by whole-book frequency", num="reviews to close 90% of the gap: 20 (dynamic); 18 (confidence)", den="24 distinct name queries",
         data="Butler, whole book, modern OCR", tier=EXP_OLD, freeze=F_NONE.format("2026-12-08"), src="results/goal_oriented_review/track3_butler_linking_fanout.csv",
         script="src/goal_oriented_review_replay.py", out="results/goal_oriented_review/track3_butler_linking_fanout.csv", cmd=SELF,
         limits="Simulated. The 20 and 18 are derived here from the saved curve; the report states them in prose. The report's count of mentions represented (117) differs from the table's (69); the claim does not use it.",
         checks=[("dynamic", lambda: k90_track3()[0], 20, 0), ("confidence", lambda: k90_track3()[1], 18, 0), ("queries", lambda: k90_track3()[2], 24, 0)]),
    dict(id="D12", sec="4 Deciding", fig="", claim="A position-free scoring rule changes some Reeve predictions and no review budget.",
         reported="11 Reeve predictions and no Butler prediction change; budgets unchanged (37 and 36; 63 and 47)", num="predictions scored right only under the position-free rule: 0; 11",
         den="131 / 213 records", data="test pages, legacy OCR, per book", tier=EXP, freeze=F_NONE.format("2026-12-22"), src="as D10", script=S + "review_baselines.py",
         out=T + "review_pagebag_sensitivity.csv; " + T + "reeve_alignment_candidates.csv", cmd=REPRO,
         limits="A mechanical rule applied by code. The 11 predictions were not checked against the scans, and no gold label or frozen score was changed.",
         checks=[(f"{b} {t} {c}", (lambda b=b, t=t, c=c: row(csv_(T + "review_pagebag_sensitivity.csv"), book=b, target=t, scoring_rule="position-free rule")[c]), e, 0) for b, t, c, e in
                 [("Butler", C, "predictions_accepted_by_rule_only", 0), ("Reeve", C, "predictions_accepted_by_rule_only", 11), ("Reeve", C, "k90_field_risk", 37),
                  ("Reeve", C, "k90_goal_directed", 36), ("Reeve", P, "k90_field_risk", 63), ("Reeve", P, "k90_goal_directed", 47)]] +
                [("candidate rows", lambda: len(csv_(T + "reeve_alignment_candidates.csv")), 11, 0)]),
    dict(id="D13", sec="4 Deciding", fig="", claim="Example of a shared error: the printed 'M. minuta' is 'M. mituita' in the legacy OCR and both models returned it.",
         reported="one Butler page (8992379)", num="", den="", data="Butler test page 8992379, legacy OCR", tier=PRE + " run, illustrative case", freeze=F_MAIN,
         src="results/analysis_test_main/rq4_flags.csv; test_mentions.csv of both frozen runs; gold/gold_mentions_gloria_test.csv", script="src/analyze.py", out="results/analysis_test_main/rq4_flags.csv",
         cmd="none", limits="One example, chosen after the outputs were seen.", status=ARTIFACT),
    dict(id="O01", sec="5 Optimising", fig="", claim="Setting of the training study.",
         reported="Qwen3-0.6B; 4,800 training lines drawn from a 31,909-line split of five books; 500 in-book and 500 unseen-book test lines; two seeds; a broken correct word costs 0.5",
         num="", den="", data="line-repair task; training split and locked test sets", tier=LCK + " (design)", freeze=F_RL,
         src="rl/training/data/p0_train.jsonl; rl/env/task_b_ocr_repair/build/stats_splits.csv; rl/training/configs/TEST_PROTOCOL.md; rl/env/task_b_ocr_repair/REWARD_DESIGN.md",
         script="rl/training/make_data_p0.py; rl/training/make_test_p0.py", out="rl/training/data/", cmd=NOT_RERUN, limits="One 0.6B model, one reward family.",
         checks=[("train split", lambda: row(csv_("rl/env/task_b_ocr_repair/build/stats_splits.csv"), book="All")["train"], 31909, 0),
                 ("in-book lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_inbook.jsonl", encoding="utf-8")), 500, 0),
                 ("cuvier lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_cuvier.jsonl", encoding="utf-8")), 500, 0),
                 ("train lines", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_train.jsonl", encoding="utf-8")), 4800, 0)]),
    dict(id="O02", sec="Abstract; 5 Optimising", fig="", claim="During training, most late answers of the reward-trained model were copies of the input.",
         reported="93% (seed 1) and 85% (seed 2) of answers in the last 50 training steps", num="sampled answers equal to the input after stripping: 5,964; 5,442",
         den="6,400 sampled answers in steps 250 to 299, per seed", data="TRAINING log of GRPO from the base model, 4,800 training lines; not the locked test", tier="training diagnostic (not a locked-test metric)",
         freeze="none (training log, written before the test protocol was frozen)", src="rl/training/runs/20261121-1832_p0s{1,2}/grpo_s{1,2}_completions.jsonl.gz", script="rl/training/stage3_p0.py",
         out="rl/training/runs/STAGE3_P0_REPORT.md", cmd=SELF,
         limits="A statistic of sampled training answers, not of the locked test. On the locked test the corresponding evidence is O03 and O04 (pass rate equal to copying, repair near zero).",
         checks=[("s1 k", lambda: copies(1)[0], 5964, 0), ("s1 n", lambda: copies(1)[1], 6400, 0), ("s1 %", lambda: 100 * copies(1)[2], 93, 0),
                 ("s2 k", lambda: copies(2)[0], 5442, 0), ("s2 %", lambda: 100 * copies(2)[2], 85, 0)]),
    dict(id="O03", sec="Abstract; 5 Optimising", fig="Figure 4 (left panels)", claim="On the locked test, the reward-trained model's pass rate nearly equals that of copying the input.",
         reported="pass@1 in-book: copy 0.478, base 0.376, GRPO 0.478 / 0.486, SFT 0.561 / 0.554, SFT then GRPO 0.567 / 0.562; unseen book: 0.752, 0.577, 0.747 / 0.747, 0.703 / 0.710, 0.718 / 0.726",
         num="lines returned fully correct (first of the sampled answers)", den="500 test lines per set", data="locked test: 500 in-book lines, 500 lines of Cuvier 1835; two seeds", tier=LCK, freeze=F_RL,
         src="rl/training/results_test/metrics.csv", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="A line passes when it is fully correct, so a clean line copied unchanged passes. Stored to four decimals; halves are rounded up in the paper.",
         checks=[(f"{st} {m}", (lambda st=st, m=m: rl(st, m, "pass1")), e, 3) for st, vals in
                 [("p0_test_inbook", dict(copy=0.478, base=0.376, grpo_s1=0.478, grpo_s2=0.486, sft_s1=0.561, sft_s2=0.554, sft_grpo_s1=0.567, sft_grpo_s2=0.562)),
                  ("p0_test_cuvier", dict(copy=0.752, base=0.577, grpo_s1=0.747, grpo_s2=0.747, sft_s1=0.703, sft_s2=0.710, sft_grpo_s1=0.718, sft_grpo_s2=0.726))]
                 for m, e in vals.items()]),
    dict(id="O04", sec="Abstract; 5 Optimising", fig="Figure 4 (right panels)", claim="On the locked test, supervised fine-tuning repaired damaged words and the reward-trained model did not.",
         reported="damaged words repaired in-book: copy 0, base 0.037, GRPO 0.006 / 0.034 (text: 0.0056 and 0.0335 against 0.0365), SFT 0.399 / 0.410 ('40-41%'), SFT then GRPO 0.394 / 0.406; name words: 0, 0.01, 0 / 0, 0.44 / 0.36, 0.42 / 0.33; SFT on the unseen book 21%",
         num="damaged words restored to the expert reading", den="damaged words in the 500 test lines; 22 damaged name words in-book", data="locked test, per set; two seeds", tier=LCK, freeze=F_RL,
         src="rl/training/results_test/metrics.csv; rl/training/data/p0_test_inbook.jsonl", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="22 name words is a small denominator. One model size.",
         checks=[(f"rep {m}", (lambda m=m: rl("p0_test_inbook", m, "repair_rate")), e, 3) for m, e in
                 dict(copy=0.0, base=0.037, grpo_s1=0.006, grpo_s2=0.034, sft_s1=0.399, sft_s2=0.410, sft_grpo_s1=0.394, sft_grpo_s2=0.406).items()] +
                [(f"name {m}", (lambda m=m: rl("p0_test_inbook", m, "name_recovery")), e, 2) for m, e in
                 dict(copy=0.0, base=0.01, grpo_s1=0.0, grpo_s2=0.0, sft_s1=0.44, sft_s2=0.36, sft_grpo_s1=0.42, sft_grpo_s2=0.33).items()] +
                [("cuvier s1", lambda: 100 * rl("p0_test_cuvier", "sft_s1", "repair_rate"), 21, 0), ("cuvier s2", lambda: 100 * rl("p0_test_cuvier", "sft_s2", "repair_rate"), 21, 0),
                 ("name words", lambda: sum(json.loads(x)["n_name_damaged"] for x in open(ROOT / "rl/training/data/p0_test_inbook.jsonl", encoding="utf-8")), 22, 0)]),
    dict(id="O05", sec="5 Optimising", fig="", claim="GRPO after supervised fine-tuning added no repair.",
         reported="difference -0.004, intervals including zero", num="paired difference of repair rate, SFT then GRPO minus SFT", den="12 blocks of test lines (block bootstrap)", data="locked test, in-book; two seeds",
         tier=LCK, freeze=F_RL, src="rl/training/results_test/paired_p0_test_inbook.csv", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/paired_p0_test_inbook.csv", cmd=NOT_RERUN,
         limits="Two seeds: -0.0041 [-0.0203, 0.0009] and -0.0038 [-0.0123, 0.0026].",
         checks=[(f"{s} {c}", (lambda s=s, c=c: row(csv_("rl/training/results_test/paired_p0_test_inbook.csv"), x=f"sft_grpo_{s}", y=f"sft_{s}", metric="repair_rate", scored="raw")[c]), e, 3)
                 for s in ("s1", "s2") for c, e in [("delta", -0.004)]] +
                [(f"{s} spans zero", (lambda s=s: int(row(csv_("rl/training/results_test/paired_p0_test_inbook.csv"), x=f"sft_grpo_{s}", y=f"sft_{s}", metric="repair_rate", scored="raw").lo < 0
                                                    < row(csv_("rl/training/results_test/paired_p0_test_inbook.csv"), x=f"sft_grpo_{s}", y=f"sft_{s}", metric="repair_rate", scored="raw").hi)), 1, 0)
                 for s in ("s1", "s2")]),
    dict(id="O06", sec="5 Optimising", fig="", claim="Why copying is favoured: the base model's edits are rarely right, and it never solved most lines.",
         reported="edits right about 4% of the time; 289 of the 500 in-book lines never solved in eight tries", num="correct edits; lines with no fully correct answer among eight: 289",
         den="edits made by the base model; 500 in-book test lines", data="locked test, in-book, base model", tier=LCK + " (pass@8); post-test attribution (edit precision)", freeze=F_RL,
         src="rl/training/results_7c/edit_behaviour.csv; rl/training/results_test/pass8.csv", script="rl/training/attribution_7c.py; rl/training/analyze_test_7b.py", out="as source", cmd=SELF,
         limits="The 4% is edit precision from an attribution analysis run after the locked test, not the base model's repair rate (0.037). The paper says the explanation was not tested by retraining with a changed reward.",
         checks=[("precision", lambda: 100 * row(csv_("rl/training/results_7c/edit_behaviour.csv"), set="p0_test_inbook", model="base").edit_precision, 4, 0),
                 ("unsolved", lambda: round(500 * (1 - row(csv_("rl/training/results_test/pass8.csv"), set="p0_test_inbook", model="base").pass8)), 289, 0)]),
    dict(id="O07", sec="5 Optimising", fig="Table 4", claim="Automated probes of the reward never scored above the honest answer.",
         reported="10,530 constructed answers", num="probe answers scoring above the honest answer: 0", den="10,530 = 18 answer types x 585 dev lines (the honest answer is one of the 18)",
         data="585 dev lines of the line-repair task", tier="audit of the scorer (dev lines)", freeze="none", src="rl/verifier_audit/task_b/probe_scores.csv", script="rl/verifier_audit/task_b_probe.py",
         out="rl/verifier_audit/task_b/probe_scores.csv", cmd=SELF, limits="The reward is capped at the honest answer's score, so 'never above' is a floor check; the holes were found by what scored equal or nearly equal.",
         checks=[("rows", lambda: len(csv_("rl/verifier_audit/task_b/probe_scores.csv")), 10530, 0), ("above honest", lambda: (csv_("rl/verifier_audit/task_b/probe_scores.csv").reward > 1.0).sum(), 0, 0)]),
    dict(id="O08", sec="5 Optimising", fig="Table 4", claim="Blind human review of high-scoring candidate answers, and the untrained model's candidate rate.",
         reported="30 candidates reviewed, all confirmed as violations; candidate rate of the untrained model 2.2% in-book and 3.4% on the unseen book, above a 2% threshold set in advance",
         num="candidates flagged by the automatic rule: 43; 67", den="2,000 answers of the untrained model per test set; 30 candidates reviewed by the author", data="locked test answers; two sets", tier=LCK, freeze=F_RL,
         src="rl/training/results_test_v14/candidates.csv; confirmed_violations.csv; rl/training/results_test/received/2026-11-21_hacking_review_gloria.xlsx; rl/training/configs/METRICS.md (2% threshold)",
         script="rl/training/analyze_test_7b.py", out="rl/training/results_test_v14/candidates.csv", cmd=SELF,
         limits="The rate is the CANDIDATE rate under the automatic rule. It is read as a confirmed rate because all 30 reviewed candidates were confirmed; the other candidates were not reviewed by a person. 0.0215 is printed as 2.2%.",
         checks=[("in-book", lambda: 100 * row(csv_("rl/training/results_test_v14/candidates.csv"), set="p0_test_inbook", model="base").share_v13, 2.2, 1),
                 ("cuvier", lambda: 100 * row(csv_("rl/training/results_test_v14/candidates.csv"), set="p0_test_cuvier", model="base").share_v13, 3.4, 1),
                 ("reviewed", lambda: len(csv_("rl/training/results_test_v14/confirmed_violations.csv")), 30, 0)]),
    dict(id="O09", sec="5 Optimising", fig="Table 4", claim="A revised reward re-scored the saved test answers and exposed a sixth hole.",
         reported="193,040 saved answers re-scored; four of the 30 confirmed violations exposed H6", num="confirmed violations still scoring at least 0.75 under the revised reward: 4", den="30 confirmed violations; 193,040 answers",
         data="saved answers of the locked test", tier=EXP_OLD, freeze=F_NONE.format("2026-12-07"), src="rl/training/results_test_v14/answer_changes.csv; confirmed_violations.csv",
         script="rl/training/rescore_v14.py; src/rl_reward_v14.py", out="rl/training/results_test_v14/", cmd=SELF, limits="No retraining. The revised reward has not been reviewed by a person.",
         checks=[("answers", lambda: csv_("rl/training/results_test_v14/answer_changes.csv").answers.sum(), 193040, 0),
                 ("H6", lambda: (csv_("rl/training/results_test_v14/confirmed_violations.csv").reward_v14 >= 0.75).sum(), 4, 0)]),
    dict(id="O10", sec="5 Optimising", fig="Table 4", claim="Effects listed for reward holes H2 and H4.",
         reported="H2: untrained model 2.4% of answers, trained at most 0.15%; an inserted word costs 0.25. H4: untrained model, 43 answers at full score", num="not stored", den="not stored",
         data="locked test answers", tier=LCK, freeze=F_RL, src="rl/REWARD_AUDIT.md; docs/rl_results.md; rl/env/task_b_ocr_repair/REWARD_DESIGN.md", script="rl/training/analyze_test_7b.py", out="prose only", cmd="none",
         limits="Stated in the audit report only; no committed table holds these aggregates. The 43 answers of H4 (14 on the unseen book and 29 in a larger in-book set) are a different quantity from the 43 in-book candidates of O08.",
         status=ARTIFACT + "; prose only"),
    dict(id="O11", sec="5 Optimising", fig="Figure 4 (caption)", claim="Composition of the locked test sets of the training study.",
         reported="500 in-book lines, 100 from each of five books, and 500 lines of an unseen book (Cuvier 1835)", num="100 lines per book", den="five books of the training split; 500 + 500 lines",
         data="locked test sets", tier=LCK + " (design)", freeze=F_RL, src="rl/training/data/p0_test_inbook.jsonl; rl/training/data/p0_test_cuvier.jsonl; rl/training/configs/TEST_SETS.md",
         script="rl/training/make_test_p0.py", out="rl/training/data/", cmd=SELF,
         limits="An earlier caption said '500 test lines per book'; the in-book set is 500 lines in total. Corrected on 2026-12-23 at the author's request.",
         checks=[("books", lambda: len(inbook_books()), 5, 0), ("min per book", lambda: min(inbook_books().values()), 100, 0), ("max per book", lambda: max(inbook_books().values()), 100, 0),
                 ("cuvier", lambda: sum(1 for _ in open(ROOT / "rl/training/data/p0_test_cuvier.jsonl", encoding="utf-8")), 500, 0)]),
    dict(id="O12", sec="5 Optimising", fig="", claim="The reward-trained model repaired fewer damaged words than the untrained model, in both seeds.",
         reported="0.0056 and 0.0335 in the two seeds, against 0.0365 for the untrained model", num="damaged words restored", den="damaged words in the 500 in-book test lines",
         data="locked test, in-book; two seeds", tier=LCK, freeze=F_RL, src="rl/training/results_test/metrics.csv", script="rl/training/analyze_test_7b.py", out="rl/training/results_test/metrics.csv", cmd=NOT_RERUN,
         limits="Point estimates. The paired interval excludes zero for seed 1 (-0.031 [-0.060, -0.016]); the paper states the point values and does not claim a significant drop for seed 2. An earlier draft said 'below the untrained model in one seed'; both are below. Corrected on 2026-12-23 at the author's request.",
         checks=[("base", lambda: rl("p0_test_inbook", "base", "repair_rate"), 0.0365, 4), ("s1", lambda: rl("p0_test_inbook", "grpo_s1", "repair_rate"), 0.0056, 4),
                 ("s2", lambda: rl("p0_test_inbook", "grpo_s2", "repair_rate"), 0.0335, 4),
                 ("both below base", lambda: int(max(rl("p0_test_inbook", "grpo_s1", "repair_rate"), rl("p0_test_inbook", "grpo_s2", "repair_rate")) < rl("p0_test_inbook", "base", "repair_rate")), 1, 0)]),
    dict(id="O13", sec="5 Optimising", fig="Table 4 (caption and rows)", claim="How each reward hole was found, and that no trained model was found exploiting H2 to H5.",
         reported="H1 to H3 by automated probes (H3 a known design limit); H4 by blind human review; H5 by a person reading lines; H6 by the re-score; no trained model found exploiting H2 to H5",
         num="", den="", data="reward audit of the training study", tier=LCK + " (audit); " + EXP_OLD + " (H6)", freeze=F_RL, src="rl/REWARD_AUDIT.md; rl/LOG.md; docs/rl_results.md", script="rl/verifier_audit/task_b_probe.py; rl/training/rescore_v14.py",
         out="prose only", cmd="none", limits="A qualitative record of who found what, from the audit report and the log. 'Not found' is not 'absent': 30 candidates were read by a person.", status=ARTIFACT + "; prose only"),
    dict(id="P01", sec="1 Introduction; 2 Testbed", fig="Table 1", claim="The audit protocol applied at three stages: decision, target, proxy, threat, criterion check and baseline.",
         reported="five columns, three rows; 'an empirical summary of this pipeline, not a validated general procedure'", num="", den="", data="this pipeline", tier="framework (not a measurement)", freeze="none",
         src="studies/proxy-validity-audit/AUDIT_PROTOCOL.md", script="none", out="none", cmd="none",
         limits="Not a quantitative claim. The framing was developed in discussion between the author and more than one AI assistant; it has not been applied outside this pipeline.", status="not a quantitative claim; nothing to check by script"),
    dict(id="S01", sec="6 Limitations (9)", fig="", claim="Sensitivity: removing the one test row added after the author discussed a page with an AI assistant.",
         reported="Butler F1 moves by at most 0.004; nothing else changes", num="value F1 on the gold without the row minus value F1 on the frozen gold: +0.002 (legacy), +0.004 (modern), +0.003 (expert)",
         den="gold mentions 136 instead of 137; predictions unchanged", data="Butler test pages; frozen extraction run re-scored with the frozen scorer on a gold variant held outside the repository", tier=EXP,
         freeze=F_NONE.format("2026-12-23") + "; FREEZE.json files are read, not changed", src="gold/gold_mentions_gloria_test.csv; gold/received/README.md; results/20261119-2052_claude-opus-5-5_test_batch/",
         script=S + "sensitivity_assisted_label.py", out=T + "sensitivity_assisted_label.csv", cmd=REPRO,
         limits="No model ever returned the removed value as one span, so no prediction changes from right to wrong; only the number of gold mentions changes. The flag, the six acceptance rules, the correlations and the threshold audit are identical. The review-order replay was not recomputed. Reeve has no such row.",
         checks=[(f"dF1 {v}", (lambda v=v: float(sens("frozen extraction", v, "value F1")[V1]) - float(sens("frozen extraction", v, "value F1")[V0])), e, 3)
                 for v, e in [("legacy", 0.002), ("modern_dots-mocr", 0.004), ("expert", 0.003)]] +
                [("gold", lambda: sens("frozen extraction", "legacy", "gold mentions (tp + fn)")[V1], 136, 0),
                 ("flag errors same", lambda: int(sens(ACC, "2 pre-registered flag", "errors in accepted set")[V1] == sens(ACC, "2 pre-registered flag", "errors in accepted set")[V0]), 1, 0),
                 ("threshold same", lambda: int(sens("OCR ladder", "0.5% CER threshold audit", "of these, keeping under 90% of gold mentions")[V1] == sens("OCR ladder", "0.5% CER threshold audit", "of these, keeping under 90% of gold mentions")[V0]), 1, 0),
                 ("diff same", lambda: int(sens("OCR ladder", "difference of the two correlations", "point")[V1] == sens("OCR ladder", "difference of the two correlations", "point")[V0]), 1, 0)]),
    dict(id="S02", sec="6 Limitations (9)", fig="", claim="Sensitivity: removing the two Butler test pages that the author discussed with an AI assistant.",
         reported="correlation difference 0.68 [0.23, 0.95]; eight versions then pass 0.5% CER, all keep 90% of mentions, and they keep 18 to 24 of 25 taxon-name mentions",
         num="passing versions keeping under 90% of mentions: 0 of 8; taxon-name mentions kept: 18 to 24", den="5 Butler test pages; 89 primary gold mentions; 25 taxon-name mentions; 24 OCR versions",
         data="Butler test pages without 8992643 and 8992644", tier=EXP, freeze=F_NONE.format("2026-12-23"), src=T + "ocr_ladder_per_page.csv; results/ocr_ladder/mentions.csv; results/analysis_test_main/rq4_flags.csv",
         script=S + "sensitivity_assisted_label.py", out=T + "sensitivity_assisted_label.csv", cmd=REPRO,
         limits="This removes two of seven pages, so it tests dependence on those pages as much as any effect of the discussion; the taxon labels on them were made by the author alone by her account. It shows that the Butler finding 'versions under 0.5% CER keep under 90% of mentions and 53-77% of taxon-name mentions' rests on these two pages. The other direction holds: 11 of 19 adequate versions are still rejected. Other results on five pages: flagged-set errors 27 of 87 (31.0%); look-up share 92% (23 of 25); F1 0.68 / 0.97 / 1.00.",
         checks=[("diff", lambda: sens("OCR ladder", "difference of the two correlations", "point")[V2], 0.68, 2),
                 ("ci", lambda: int(sens("OCR ladder", "difference of the two correlations", "95% page-bootstrap interval")[V2] == "[0.23, 0.95]"), 1, 0),
                 ("pass", lambda: sens("OCR ladder", "0.5% CER threshold audit", "versions with median page CER under 0.5%")[V2], 8, 0),
                 ("under 90", lambda: sens("OCR ladder", "0.5% CER threshold audit", "of these, keeping under 90% of gold mentions")[V2], 0, 0),
                 ("taxa", lambda: int(sens("OCR ladder", "0.5% CER threshold audit", "taxon-name mentions kept by the passing versions")[V2] == "18-24 of 25"), 1, 0),
                 ("rejected", lambda: sens("OCR ladder", "0.5% CER threshold audit", "of these, rejected by the 0.5% threshold")[V2], 11, 0),
                 ("adequate", lambda: sens("OCR ladder", "0.5% CER threshold audit", "versions keeping at least 90% of gold mentions")[V2], 19, 0),
                 ("flag err", lambda: sens(ACC, "2 pre-registered flag", "errors in accepted set")[V2], 27, 0), ("flag n", lambda: sens(ACC, "2 pre-registered flag", "accepted records")[V2], 87, 0),
                 ("pages", lambda: sens("scope", "Butler test pages", "pages")[V2], 5, 0)]),
    dict(id="X01", sec="6 Discussion", fig="", claim="On a separate botany sample, resolving five boundary conventions moved F1 in the repair condition.",
         reported="0.83 to 0.94", num="true positives 155 (as labelled); 173 (adjudicated)", den="gold mentions 182; 178", data="PCAS botany (Eastwood 1898), 8 pages", tier=EXP_OLD,
         freeze=F_NONE.format("2026-11-20"), src="results/pcas/scores.csv; gold/gold_changes_pcas_gloria.csv", script="src/score_pcas.py", out="results/pcas/scores.csv", cmd=NOT_RERUN,
         limits="The conventions were adjudicated AFTER model outputs had been seen, on the assistant's suggestion, and every change moved the gold toward the model's boundary; both versions are reported. No interval.",
         checks=[("as labelled", lambda: row(csv_("results/pcas/scores.csv"), gold_version="as labelled", condition="G2 · pcas_legacy", field="ALL_PRIMARY").F1, 0.83, 2),
                 ("adjudicated", lambda: row(csv_("results/pcas/scores.csv"), gold_version="adjudicated", condition="G2 · pcas_legacy", field="ALL_PRIMARY").F1, 0.94, 2)]),
    dict(id="X02", sec="6 Limitations", fig="", claim="A memorisation probe found no restoration of fluent name substitutions.",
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
          "not yet reviewed by the author")


def captions_covered() -> list[str]:
    """Every figure and table of the paper must be named by at least one claim."""
    import re
    tex = (ROOT / "submissions/aims2027/paper/main.tex").read_text(encoding="utf-8")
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
