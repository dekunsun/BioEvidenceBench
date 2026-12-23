"""Sensitivity of the Butler results to the test label that came out of a discussion with an AI
assistant (exploratory; DEVIATIONS.md, entry of 2026-12-23, written before this was run).

gold/received/README.md records that one locality row on Butler test page 8992643 was added by the
author after she discussed the page with an AI assistant, and that pages 8992643 and 8992644 were
discussed with it. Three gold variants are compared, Butler only:

  V0  the frozen test gold
  V1  the frozen gold without that row (the author's independent version of the page)
  V2  the frozen gold without pages 8992643 and 8992644 (five test pages instead of seven)

No frozen file is changed: the V1 gold is written to a temporary directory outside the repository
and scored with the frozen scorer's own functions, so every prediction is matched again and the
gold denominator changes with the variant. V2 drops the two pages from predictions and gold alike.
No model is called. The review-order replay is not recomputed.

    python studies/proxy-validity-audit/scripts/sensitivity_assisted_label.py
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from common_aims import FROZEN_OPUS_RUN, GOLD_TEST, ROOT, SEED, TABLES, ocr_name   # puts src/ on the path
import analysis
import score
import cross_representation as cr
from ocr_ladder_intervals import MISTRAL_RUN, MISTRAL_VERSION, N_BOOT, f1

PAGE, START, END, FIELD = 8992643, 719, 759, "locality"
TEXT = "Sule Skerry Lighthouse (Sutherlandshire)"
DROPPED = [8992643, 8992644]
BOOK = "Butler"
V = ["V0_frozen_gold", "V1_without_discussed_row", "V2_without_two_discussed_pages"]


def gold_without_row(tmp: Path) -> Path:
    g = pd.read_csv(GOLD_TEST)
    hit = (g.page_id == PAGE) & (g.start == START) & (g.end == END) & (g.field == FIELD) & (g.text == TEXT)
    if hit.sum() != 1:
        raise SystemExit("the discussed row was not found exactly once in the test gold")
    out = tmp / "gold_test_without_discussed_row.csv"
    g[~hit].to_csv(out, index=False)
    return out


def counts(by_page: pd.DataFrame, version: str, pages: list[int]) -> tuple[int, int, int]:
    b = by_page[(by_page.condition == "G1") & by_page.field.isin(score.PRIMARY_FIELDS) & (by_page.version == version)
                & by_page.page_id.isin(pages)]
    return int(b.value_tp.sum()), int(b.value_fp.sum()), int(b.value_fn.sum())


def main() -> None:
    split = pd.read_csv(ROOT / "data" / "sample_split.csv").query("split == 'test' and book == @BOOK")
    pages7 = sorted(int(p) for p in split.PageID)
    pages5 = [p for p in pages7 if p not in DROPPED]
    rows = []

    def add(analysis_, item, measure, v0, v1, v2):
        rows.append({"analysis": analysis_, "item": item, "measure": measure, V[0]: v0, V[1]: v1, V[2]: v2})

    with tempfile.TemporaryDirectory() as tmp:
        gold_v1 = gold_without_row(Path(tmp))
        det0 = score.score_run_detail(FROZEN_OPUS_RUN, GOLD_TEST, "test")
        det1 = score.score_run_detail(FROZEN_OPUS_RUN, gold_v1, "test")
        m0 = score.score_run_detail(MISTRAL_RUN, GOLD_TEST, "test")["by_page"]
        m1 = score.score_run_detail(MISTRAL_RUN, gold_v1, "test")["by_page"]
    bp0, bp1 = det0["by_page"], det1["by_page"]

    # 1. frozen extraction run, value level, primary fields
    ref = pd.read_csv(ROOT / "results" / "analysis_test_main" / "scores.csv")
    for version in ["legacy", "modern_dots-mocr", "expert"]:
        c = [counts(bp0, version, pages7), counts(bp1, version, pages7), counts(bp0, version, pages5)]
        r = ref[(ref.model == "claude-opus-5-5") & (ref.condition == "G1") & (ref.field == "ALL_PRIMARY") & (ref.book == BOOK)
                & (ref.version == version)].iloc[0]
        if round(float(f1(*c[0])), 3) != r.value_F1 or c[0][0] + c[0][2] != r.gold:
            raise SystemExit(f"V0 does not reproduce results/analysis_test_main/scores.csv for {version}")
        add("frozen extraction", version, "gold mentions (tp + fn)", *[t + n for t, _, n in c])
        add("frozen extraction", version, "predictions (tp + fp)", *[t + p for t, p, _ in c])
        add("frozen extraction", version, "true positives", *[t for t, _, _ in c])
        add("frozen extraction", version, "value precision", *[round(t / (t + p), 3) for t, p, _ in c])
        add("frozen extraction", version, "value recall", *[round(t / (t + n), 3) for t, _, n in c])
        add("frozen extraction", version, "value F1", *[round(float(f1(*x)), 3) for x in c])

    # 2. and 3. records extracted from legacy OCR: flag and six acceptance rules
    flags = pd.read_csv(ROOT / "results" / "analysis_test_main" / "rq4_flags.csv")
    flags = flags[(flags.condition == "G1") & flags.field.isin(score.PRIMARY_FIELDS)]
    sec = pd.read_csv(cr.SECOND_TEXT)
    sec = sec[(sec.condition == "G1") & sec.field.isin(score.PRIMARY_FIELDS)]
    img = pd.read_csv(cr.SECOND_IMAGE)
    img = img[img.field.isin(score.PRIMARY_FIELDS)]
    prim = flags[flags.version == "legacy"].sort_values(["page_id", "i"]).reset_index(drop=True)
    gate = np.array([s in analysis.CLEAN and analysis.type_check(f, "" if pd.isna(v) else str(v))[0]
                     for s, f, v in zip(prim.status, prim.field, prim.value)])
    strat = {"1 always accept": np.ones(len(prim), bool), "2 pre-registered flag": prim.flagged.to_numpy(bool),
             "3 second model, legacy OCR": gate & cr.value_match(prim, sec[sec.version == "legacy"]),
             "4 look-up, modern OCR": gate & cr.lookup(prim, "modern_dots-mocr"),
             "5 second model, modern OCR": gate & cr.value_match(prim, sec[sec.version == "modern_dots-mocr"]),
             "6 second model, page image": gate & cr.value_match(prim, img)}
    err0 = (prim.outcome != "tp_value").to_numpy()
    # under V1 a prediction that was right only against the removed row becomes wrong
    lost = ((prim.page_id == PAGE) & (prim.field == FIELD) & (prim.outcome == "tp_value") & (prim.gold_text == TEXT)).to_numpy()
    err1 = err0 | lost
    tp_change = counts(bp0, "legacy", pages7)[0] - counts(bp1, "legacy", pages7)[0]
    if tp_change != int(lost.sum()):
        raise SystemExit("per-prediction outcomes under V1 do not agree with the frozen scorer run on the V1 gold")
    b7 = (prim.book == BOOK).to_numpy()
    b5 = b7 & ~prim.page_id.isin(DROPPED).to_numpy()
    sel = [(b7, err0), (b7, err1), (b5, err0)]
    kept = {}
    for name, acc in strat.items():
        a = [(int((b & acc).sum()), int((b & acc & e).sum()), int((b & ~acc).sum())) for b, e in sel]
        kept[name] = a
        add("acceptance rules, legacy OCR", name, "accepted records", *[x[0] for x in a])
        add("acceptance rules, legacy OCR", name, "errors in accepted set", *[x[1] for x in a])
        add("acceptance rules, legacy OCR", name, "error rate in accepted set (%)", *[round(100 * x[1] / max(x[0], 1), 1) for x in a])
        add("acceptance rules, legacy OCR", name, "referred records", *[x[2] for x in a])
    if kept["2 pre-registered flag"][0][:2] != (130, 50) or kept["4 look-up, modern OCR"][0][:2] != (85, 5):
        raise SystemExit("V0 does not reproduce the committed counts of the flag and the look-up")
    same, look, mod = kept["3 second model, legacy OCR"], kept["4 look-up, modern OCR"], kept["5 second model, modern OCR"]
    add("acceptance rules, legacy OCR", "look-up against second model on modern OCR", "errors removed by the look-up (rule 3 minus rule 4)",
        *[same[i][1] - look[i][1] for i in range(3)])
    add("acceptance rules, legacy OCR", "look-up against second model on modern OCR", "errors removed by the second model (rule 3 minus rule 5)",
        *[same[i][1] - mod[i][1] for i in range(3)])
    add("acceptance rules, legacy OCR", "look-up against second model on modern OCR", "share of the reduction reached by the look-up (%)",
        *[round(100 * (same[i][1] - look[i][1]) / (same[i][1] - mod[i][1]), 1) for i in range(3)])

    # 4. OCR ladder over 24 versions: per-page counts with the row or the pages removed
    d0 = pd.read_csv(TABLES / "ocr_ladder_per_page.csv").query("book == @BOOK").copy()
    pred = pd.read_csv(ROOT / "results" / "review_signals" / "predictions.csv")
    pred = pred[(pred.condition == "G1") & (pred.page_id == PAGE) & (pred.field == FIELD) & (pred.outcome == "tp_value")
                & (pred.gold_text == TEXT)]
    k = pred.assign(ocr=pred.version.map(ocr_name)).groupby("ocr").size()
    men = pd.read_csv(ROOT / "results" / "ocr_ladder" / "mentions.csv").query("split == 'test' and book == @BOOK")
    men = men[men.field.isin(score.PRIMARY_FIELDS)]
    the_row = men[(men.page_id == PAGE) & (men.start == START) & (men.end == END) & (men.field == FIELD)].set_index("ocr").preserved
    d1 = d0.copy()
    mistral = ocr_name(MISTRAL_VERSION)
    for i, r in d1[d1.page_id == PAGE].iterrows():
        if r.ocr == mistral:        # this version is scored by the frozen scorer on each gold
            t, p, n = [counts(m.assign(run=""), MISTRAL_VERSION, [PAGE]) for m in (m1,)][0]
            d1.loc[i, ["tp", "fp", "fn"]] = [t, p, n]
        else:
            lost_tp = int(k.get(r.ocr, 0))
            d1.loc[i, ["tp", "fp", "fn"]] = [r.tp - lost_tp, r.fp + lost_tp, r.fn - (1 - lost_tp)]
        d1.loc[i, ["pres_num", "pres_den"]] = [r.pres_num - int(the_row[r.ocr]), r.pres_den - 1]
    if counts(m0, MISTRAL_VERSION, [PAGE]) != tuple(int(x) for x in d0[(d0.ocr == mistral) & (d0.page_id == PAGE)][["tp", "fp", "fn"]].iloc[0]):
        raise SystemExit("V0 does not reproduce the per-page counts of the 24th OCR version")
    d2 = d0[~d0.page_id.isin(DROPPED)]
    tax = men[men.field == "taxon"]
    rng_seed, out_stats, passing = SEED, [], []
    for d, pg in [(d0, pages7), (d1, pages7), (d2, pages5)]:
        ocrs = sorted(d.ocr.unique())
        cube = {c: d.pivot(index="ocr", columns="page_id", values=c).loc[ocrs, pg].to_numpy(float)
                for c in ["tp", "fp", "fn", "page_cer", "pres_num", "pres_den"]}

        def stats(idx):
            F = f1(cube["tp"][:, idx].sum(1), cube["fp"][:, idx].sum(1), cube["fn"][:, idx].sum(1))
            P = cube["pres_num"][:, idx].sum(1) / cube["pres_den"][:, idx].sum(1)
            C = np.median(cube["page_cer"][:, idx], axis=1)
            return F, P, C, spearmanr(F, -C).statistic, spearmanr(F, P).statistic

        F, P, C, rc, rp = stats(np.arange(len(pg)))
        rng = np.random.default_rng(rng_seed)
        boot = np.array([stats(rng.integers(0, len(pg), len(pg)))[3:] for _ in range(N_BOOT)])
        boot = boot[~np.isnan(boot).any(axis=1)]
        ci = lambda v: "[{:.2f}, {:.2f}]".format(*np.percentile(v, [2.5, 97.5]))
        out_stats.append((len(ocrs), round(float(-rc), 2), ci(-boot[:, 0]), round(float(rp), 2), ci(boot[:, 1]),
                          round(float(rp - rc), 2), ci(boot[:, 1] - boot[:, 0])))
        ok = C < 0.005
        t = tax[tax.page_id.isin(pg)].groupby("ocr").preserved.agg(["sum", "size"])
        tf = tax[tax.page_id.isin(pg)].groupby("ocr").preserved_folded.sum()
        kept_t = [int(t.loc[o, "sum"]) for o, p in zip(ocrs, ok) if p]
        kept_f = [int(tf.loc[o]) for o, p in zip(ocrs, ok) if p]
        n_tax = int(t["size"].iloc[0])
        passing.append((int(ok.sum()), int((P[ok] < 0.90).sum()), int((P >= 0.90).sum()), int(((P >= 0.90) & ~ok).sum()),
                        f"{min(kept_t)}-{max(kept_t)} of {int(t['size'].iloc[0])}" if kept_t else "none pass",
                        f"{100 * min(kept_t) / t['size'].iloc[0]:.0f}-{100 * max(kept_t) / t['size'].iloc[0]:.0f}" if kept_t else "none pass",
                        f"{min(kept_f)}-{max(kept_f)} of {int(t['size'].iloc[0])}" if kept_f else "none pass",
                        sum(k < 0.90 * n_tax for k in kept_t), sum(k < 0.90 * n_tax for k in kept_f),
                        int(cube["pres_den"][0].sum()), n_tax))
    if (out_stats[0][1], out_stats[0][3], out_stats[0][5]) != (-0.11, 0.96, 0.84) or passing[0][:2] != (4, 3):
        raise SystemExit("V0 does not reproduce the committed OCR-ladder statistics")
    for j, (item, measure) in enumerate([("24 OCR versions", "OCR versions"), ("rank correlation of F1 with page CER", "Spearman rho"),
                                         ("rank correlation of F1 with page CER", "page-resampling range, 2,000 random draws (the paper uses exact enumeration)"),
                                         ("rank correlation of F1 with mention survival", "Spearman rho"),
                                         ("rank correlation of F1 with mention survival", "page-resampling range, 2,000 random draws (the paper uses exact enumeration)"),
                                         ("difference of the two correlations", "point"),
                                         ("difference of the two correlations", "page-resampling range, 2,000 random draws (the paper uses exact enumeration)")]):
        add("OCR ladder", item, measure, *[s[j] for s in out_stats])
    # Two denominators are in play and must not be read against each other: the 90% target is on all
    # primary gold mentions (five fields); the taxon rows count taxon-name mentions only.
    for j, measure in enumerate(["versions with median page CER under 0.5%", "of these, keeping under 90% of gold mentions",
                                 "versions keeping at least 90% of gold mentions", "of these, rejected by the 0.5% threshold",
                                 "taxon-name mentions kept by the passing versions", "the same as a share (%)",
                                 "taxon-name mentions kept, ligatures and glyph variants folded",
                                 "passing versions keeping under 90% of taxon-name mentions",
                                 "passing versions keeping under 90% of taxon-name mentions, ligatures folded",
                                 "denominator: primary gold mentions (five fields)", "denominator: taxon-name mentions"]):
        add("OCR ladder", "0.5% CER threshold audit", measure, *[p[j] for p in passing])
    add("scope", "Butler test pages", "pages", len(pages7), len(pages7), len(pages5))

    t = pd.DataFrame(rows)
    t.to_csv(TABLES / "sensitivity_assisted_label.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 60, "display.max_rows", 200):
        print(t.to_string(index=False))


if __name__ == "__main__":
    main()
