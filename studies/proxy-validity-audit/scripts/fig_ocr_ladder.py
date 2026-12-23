"""Figure 1 of the paper: value F1 against page CER and against gold-mention preservation,
24 OCR versions per book, test pages (exploratory). Reads tables/ocr_ladder_per_page.csv
(written by ocr_ladder_intervals.py) and tables/ocr_ladder_intervals.csv.

    python studies/proxy-validity-audit/scripts/fig_ocr_ladder.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common_aims import BOOKS, FIGS, TABLES

COL = {"Butler": "#2a78d6", "Reeve": "#e8663a"}
INK, MUTED, GRID = "#111111", "#555555", "#e4e4e4"


def main() -> None:
    d = pd.read_csv(TABLES / "ocr_ladder_per_page.csv")
    iv = pd.read_csv(TABLES / "ocr_ladder_intervals.csv").set_index(["book", "statistic"])
    g = d.groupby(["book", "ocr"]).agg(tp=("tp", "sum"), fp=("fp", "sum"), fn=("fn", "sum"),
                                         cer=("page_cer", "median"), num=("pres_num", "sum"),
                                         den=("pres_den", "sum")).reset_index()
    g["f1"] = 2 * g.tp / (2 * g.tp + g.fp + g.fn)
    g["pres"] = g.num / g.den
    plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 2.1), sharey=True)
    for bi, book in enumerate(BOOKS):
        b = g[g.book == book]
        for j, (col, lab, key) in enumerate([("cer", "median page CER (%)", "rho(F1, -page CER)"),
                                              ("pres", "gold mentions intact after OCR", "rho(F1, preservation)")]):
            ax = axes[2 * bi + j]
            x = b[col] * (100 if col == "cer" else 1)
            ax.scatter(x, b.f1, s=13, color=COL[book], edgecolor="white", linewidth=0.5, zorder=3)
            leg = b[b.ocr == "legacy (BHL)"].iloc[0]
            lx = leg[col] * (100 if col == "cer" else 1)
            ax.annotate("legacy", (lx, leg.f1), xytext=(-4, 3) if col == "cer" else (5, -2),
                        textcoords="offset points", ha="right" if col == "cer" else "left", color=MUTED, fontsize=6.5)
            if col == "cer":
                ax.axvline(0.5, color=MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
            else:
                ax.axvline(0.90, color=MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
                ax.set_xlim(0.55, 1.01)
            r = iv.loc[(book, key)]
            sign = -1 if col == "cer" else 1          # show the correlation with CER itself
            lo, hi = sorted([sign * r.ci_lo, sign * r.ci_hi])
            z = lambda v: round(float(v), 2) + 0.0        # no "-0.00"
            ax.set_title(f"{book}\n$\\rho$ = {z(sign * r.point):+.2f}  [{z(lo):+.2f}, {z(hi):+.2f}]", fontsize=6.8, color=INK, loc="left")
            ax.set_xlabel(lab, color=INK)
            ax.grid(color=GRID, linewidth=0.6)
            ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            for s in ("left", "bottom"):
                ax.spines[s].set_color(MUTED)
            ax.tick_params(colors=MUTED, length=2)
    axes[0].set_ylabel("extraction value F1", color=INK)
    axes[0].set_ylim(0.55, 1.0)
    fig.tight_layout(pad=0.3, w_pad=0.6)
    fig.savefig(FIGS / "fig1_ocr_ladder.pdf")
    fig.savefig(FIGS / "fig1_ocr_ladder.png", dpi=200)


if __name__ == "__main__":
    main()
