"""Figure: the three decision checks at a glance (text card, every number read from a project file).

    python studies/proxy-validity-audit/scripts/fig_overview.py
    -> studies/proxy-validity-audit/figures/fig0_overview.{pdf,png}

A: tables/threshold_per_system.csv (Butler, all pages, versions under 0.5% median page CER; exploratory).
B: results/analysis_test_main/rq4_flags.csv (G1, primary fields, legacy OCR; pre-registered).
C: rl/training/results_test/metrics.csv (pass@1 on the unseen book; locked test).
"""
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "scripts")); sys.path.insert(0, str(ROOT / "src"))
import common_aims  # noqa: E402,F401
import score  # noqa: E402

BLUE, RED, INK, MUTED = "#1f5fa8", "#b23b3b", "#111111", "#555555"


def pct(x, d=1):
    """Half-up rounding, as everywhere else in the paper (0.5765 prints as 57.7%)."""
    q = Decimal(1).scaleb(-d)
    return f"{(Decimal(str(x)) * 100).quantize(q, rounding=ROUND_HALF_UP)}%"


def main() -> None:
    t = pd.read_csv(HERE / "tables" / "threshold_per_system.csv")
    t = t[(t.book == "Butler") & (t.pages_used == "all pages") & t["passes_0.5%"]]
    lo, hi, den = int(t.taxon_kept_exact.min()), int(t.taxon_kept_exact.max()), int(t.taxon_mentions.iloc[0])
    f = pd.read_csv(ROOT / "results" / "analysis_test_main" / "rq4_flags.csv")
    f = f[(f.condition == "G1") & f.field.isin(score.PRIMARY_FIELDS) & (f.version == "legacy")]
    flag = {b: (int(g.flagged.astype(bool).sum()), len(g), int((g[g.flagged.astype(bool)].outcome != "tp_value").sum())) for b, g in f.groupby("book")}
    m = pd.read_csv(ROOT / "rl" / "training" / "results_test" / "metrics.csv")
    m = m[m["set"] == "p0_test_cuvier"].set_index("model").pass1
    cards = [
        ("A   Select an OCR system", "Exploratory · Butler, 7 test pages",
         f"{len(t)} systems below 0.5%", "median page character error rate",
         f"{round(100 * lo / den)}–{round(100 * hi / den)}% intact", f"of {den} taxon-name mentions, exact characters"),
        ("B   Skip human review", "Pre-registered · legacy OCR, two books",
         f"{pct(flag['Butler'][0] / flag['Butler'][1])} / {pct(flag['Reeve'][0] / flag['Reeve'][1])}", "of records flagged for acceptance (Butler / Reeve)",
         f"{pct(flag['Butler'][2] / flag['Butler'][0])} / {pct(flag['Reeve'][2] / flag['Reeve'][0])}", "of the flagged records wrong"),
        ("C   Judge a trained repair model", "Locked test · 500 lines of an unseen book",
         f"{pct(m['base'])} → {pct(m['grpo_s1'])}", "lines fully correct, base model to GRPO (seed 1)",
         f"{pct(m['copy'])} by copying", "the same lines returned unedited"),
    ]
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.55))
    for ax, (title, tier, n1, l1, n2, l2) in zip(axes, cards):
        ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.text(0, 0.98, title, fontsize=8.5, fontweight="bold", color=INK, va="top")
        ax.text(0, 0.83, tier, fontsize=6.3, color=MUTED, va="top")
        ax.plot([0, 0.97], [0.72, 0.72], color="#cfd4da", lw=0.8)
        ax.text(0, 0.64, n1, fontsize=10.5, fontweight="bold", color=BLUE, va="top")
        ax.text(0, 0.44, l1, fontsize=6.3, color=MUTED, va="top")
        ax.text(0, 0.30, n2, fontsize=10.5, fontweight="bold", color=RED, va="top")
        ax.text(0, 0.10, l2, fontsize=6.3, color=MUTED, va="top")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02, wspace=0.08)
    for ext in ("pdf", "png"):
        fig.savefig(HERE / "figures" / f"fig0_overview.{ext}", dpi=300)
    print([c[2] + " | " + c[4] for c in cards])


if __name__ == "__main__":
    main()
