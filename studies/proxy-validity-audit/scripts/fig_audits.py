"""Figures 2 to 4 of the paper. They draw numbers that are already in committed tables; nothing is
computed here beyond reading and plotting.

  fig2_cross_representation  tables/cross_representation.csv (legacy-OCR rows)            exploratory
  fig3_review_budgets        tables/review_baselines.csv                                  exploratory
  fig4_reward_training       rl/training/results_test/metrics.csv (locked test, v1.3)     locked test

    python studies/proxy-validity-audit/scripts/fig_audits.py
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common_aims import BOOKS, FIGS, STUDY, TABLES

COL = {"Butler": "#2a78d6", "Reeve": "#e8663a"}          # same book colours as Figure 1
INK, MUTED, GRID, PALE = "#111111", "#555555", "#e4e4e4", "#d6d6d6"
ROOT = STUDY.parents[1]


def half_up(v, dec):
    """Round halves up, as the tables in the paper do (0.4775 is printed 0.478)."""
    return str(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))


def style(ax, grid_axis="x"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=2)


def save(fig, name):
    fig.savefig(FIGS / f"{name}.pdf")
    fig.savefig(FIGS / f"{name}.png", dpi=200)
    plt.close(fig)


def fig_cross():
    d = pd.read_csv(TABLES / "cross_representation.csv")
    d = d[d.primary_text == "legacy"]
    rows = [("direct", "always (no check)"), ("rq4_flag", "pre-registered flag"),
            ("second_same", "2nd model, same legacy OCR"), ("lookup_modern", "look-up in modern OCR, no model"),
            ("second_modern", "2nd model, modern OCR"), ("second_image", "2nd model, page image")]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.75), sharey=True)
    for ax, book in zip(axes, BOOKS):
        b = d[d.book == book].set_index("strategy")
        n = int(b.candidates.iloc[0])
        for i, (key, _) in enumerate(rows):
            r = b.loc[key]
            ok, err, ref = int(r.accepted - r.errors_accepted), int(r.errors_accepted), int(r.referred)
            ax.barh(i, ok, color=PALE, height=0.62, edgecolor="white", linewidth=0.8)
            ax.barh(i, err, left=ok, color=INK, height=0.62, edgecolor="white", linewidth=0.8)
            ax.barh(i, ref, left=ok + err, color="white", height=0.62, edgecolor=MUTED, linewidth=0.5, hatch="////")
            ax.text(n * 1.02, i, f"{err} wrong ({half_up(100 * err / int(r.accepted), 1)}%), {ref} referred",
                    va="center", ha="left", fontsize=6.2, color=INK)
        ax.set_xlim(0, n * 2.05)
        ax.set_xticks([0, 50, 100] + ([150, 200] if n > 150 else []))
        ax.set_title(f"{book} ({n} records from legacy OCR)", fontsize=6.8, color=INK, loc="left")
        ax.set_xlabel("records", color=INK)
        style(ax)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, colors=INK)
    axes[0].set_yticks(range(len(rows)), [lab for _, lab in rows])
    axes[0].invert_yaxis()
    h = [plt.Rectangle((0, 0), 1, 1, fc=PALE), plt.Rectangle((0, 0), 1, 1, fc=INK),
         plt.Rectangle((0, 0), 1, 1, fc="white", ec=MUTED, lw=0.5, hatch="////")]
    fig.legend(h, ["accepted, correct", "accepted, wrong", "referred to review"], ncol=3, frameon=False,
               loc="upper right", bbox_to_anchor=(1.0, 1.02), fontsize=6.5, handlelength=1.4, columnspacing=1.2)
    fig.tight_layout(pad=0.3, w_pad=0.8, rect=(0, 0, 1, 0.93))
    save(fig, "fig2_cross_representation")


def fig_review():
    d = pd.read_csv(TABLES / "review_baselines.csv").set_index(["target", "book"])
    orders = [("k90_random", "random"), ("k90_error_risk", "error risk"), ("k90_field_only", "target field first"),
              ("k90_field_risk", "field, then risk"), ("k90_no_fanout", "dynamic, no fan-out"),
              ("k90_no_dedup", "dynamic, no repeat discount"), ("k90_goal_directed", "dynamic queue")]
    goals = [("taxon checklist", "Taxon checklist"), ("page taxon x locality pairs", "Taxon and locality pairs")]
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 1.75), sharey=True)
    for gi, (goal, glab) in enumerate(goals):
        for bi, book in enumerate(BOOKS):
            ax = axes[2 * gi + bi]
            r = d.loc[(goal, book)]
            for i, (key, _) in enumerate(orders):
                v = r[key]
                if pd.isna(v):
                    ax.text(2, i, "not applicable", va="center", ha="left", fontsize=6, color=MUTED)
                    continue
                ax.barh(i, v, color=COL[book], height=0.62)
                ax.text(v + 4, i, f"{int(v)}", va="center", ha="left", fontsize=6.5, color=INK)
            ax.set_xlim(0, 235)
            ax.set_xticks([0, 100, 200])
            ax.set_title(f"{glab}\n{book} ({int(r['items'])} records)", fontsize=6.8, color=INK, loc="left")
            style(ax)
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", length=0, colors=INK)
    axes[0].set_yticks(range(len(orders)), [lab for _, lab in orders])
    axes[0].invert_yaxis()
    fig.supxlabel("simulated reviews needed to close 90% of the gap", fontsize=7.5, color=INK, x=0.6)
    fig.tight_layout(pad=0.3, w_pad=0.6)
    save(fig, "fig3_review_budgets")


def fig_reward():
    m = pd.read_csv(ROOT / "rl/training/results_test/metrics.csv").set_index(["set", "model"])
    models = [("Copy the input", ["copy"]), ("Base", ["base"]), ("GRPO from base", ["grpo_s1", "grpo_s2"]),
              ("SFT", ["sft_s1", "sft_s2"]), ("SFT then GRPO", ["sft_grpo_s1", "sft_grpo_s2"])]
    panels = [("p0_test_inbook", "pass1", "Proxy: pass@1, in-book", (0.3, 1.0)),
              ("p0_test_cuvier", "pass1", "Proxy: pass@1, unseen book", (0.3, 1.0)),
              ("p0_test_inbook", "repair_rate", "Target: words repaired", (-0.03, 0.72)),
              ("p0_test_inbook", "name_recovery", "Target: name words repaired", (-0.03, 0.72))]
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 1.55), sharey=True)
    for ax, (st, col, title, xlim) in zip(axes, panels):
        copy = m.loc[(st, "copy"), col]
        ax.axvline(copy, color=MUTED, linewidth=0.7, linestyle=(0, (3, 2)), zorder=1)
        for i, (_, keys) in enumerate(models):
            vals = [m.loc[(st, k), col] for k in keys]
            for j, v in enumerate(vals):
                ax.scatter(v, i, s=14, zorder=3, linewidth=0.9, edgecolor=INK,
                           color=INK if j == 0 else "white")
            dec = 3 if col != "name_recovery" else 2
            ax.text(max(vals) + 0.045 * (xlim[1] - xlim[0]), i, " / ".join(half_up(v, dec) for v in vals),
                    va="center", ha="left", fontsize=6.2, color=INK)
        ax.set_xlim(*xlim)
        ax.set_ylim(len(models) - 0.5, -0.6)
        ax.set_title(title, fontsize=6.8, color=INK, loc="left")
        style(ax)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, colors=INK)
    axes[0].set_yticks(range(len(models)), [lab for lab, _ in models])
    fig.tight_layout(pad=0.3, w_pad=0.6)
    save(fig, "fig4_reward_training")


if __name__ == "__main__":
    plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "hatch.linewidth": 0.5, "hatch.color": MUTED})
    fig_cross()
    fig_review()
    fig_reward()
