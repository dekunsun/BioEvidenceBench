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
    """Each acceptance rule as one labelled point: records it refers against errors it leaves."""
    d = pd.read_csv(TABLES / "cross_representation.csv")
    d = d[d.primary_text == "legacy"]
    mb = pd.read_csv(TABLES / "matched_review_budget.csv")
    rows = [("direct", "always accept"), ("rq4_flag", "pre-registered flag"),
            ("second_same", "2nd model, legacy OCR"), ("lookup_modern", "look-up, modern OCR"),
            ("second_modern", "2nd model, modern OCR"), ("second_image", "2nd model, page image")]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.8))
    for ax, book in zip(axes, BOOKS):
        b = d[d.book == book].set_index("strategy")
        n, e = int(b.candidates.iloc[0]), int(b.loc["direct", "errors_accepted"])
        xmax = int(b.referred.max())
        # reference: k records sent to review at random remove k * e / n errors in expectation
        ax.plot([0, xmax], [e, e - xmax * e / n], color=MUTED, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
        ax.annotate("random routing", (xmax * 0.5, e - xmax * 0.5 * e / n), xytext=(0, 2), textcoords="offset points",
                    ha="left", va="bottom", fontsize=6, color=MUTED)
        rk = mb[mb.book == book]
        ax.plot(rk.budget, e - rk.error_risk_order, color=MUTED, linewidth=0.8, marker="s", markersize=2.6,
                markerfacecolor="white", zorder=2)
        mid = rk[rk.budget == 30].iloc[0]
        ax.annotate("error-risk\norder", (mid.budget, e - mid.error_risk_order), xytext=(-5, -7),
                    textcoords="offset points", ha="right", va="center", fontsize=6, color=MUTED, linespacing=0.95)
        pts = [(int(b.loc[k, "referred"]), int(b.loc[k, "errors_accepted"])) for k, _ in rows]
        groups = [[0]]                     # points that would print on top of each other share one label
        for i in range(1, len(pts)):
            px, py = pts[groups[-1][0]]
            near = abs(pts[i][0] - px) <= 0.07 * xmax and abs(pts[i][1] - py) <= 0.07 * e
            groups[-1].append(i) if near else groups.append([i])
        for g in groups:
            for i in g:
                ax.scatter(*pts[i], s=22, color=COL[book], edgecolor="white", linewidth=0.7, zorder=4)
            lab = str(g[0] + 1) if len(g) == 1 else f"{g[0] + 1}\u2013{g[-1] + 1}" if len(g) > 2 else f"{g[0] + 1}, {g[1] + 1}"
            gx, gy = max(pts[i][0] for i in g), sum(pts[i][1] for i in g) / len(g)
            ax.annotate(lab, (gx, gy), xytext=(5, 1), textcoords="offset points", ha="left", va="center",
                        fontsize=6.8, color=INK, fontweight="bold", zorder=5)
        for i, (key, lab) in enumerate(rows):
            r = b.loc[key]
            ax.text(1.05, 0.95 - 0.165 * i, f"{i + 1}", transform=ax.transAxes, fontsize=6.4, color=INK,
                    va="center", ha="left", fontweight="bold")
            ax.text(1.11, 0.95 - 0.165 * i, f"{lab} ({int(r.errors_accepted)} of {int(r.accepted)})",
                    transform=ax.transAxes, fontsize=6.2, color=INK, va="center", ha="left")
        ax.set_xlim(-xmax * 0.05, xmax * 1.22)
        ax.set_ylim(-e * 0.07, e * 1.1)
        ax.set_xticks(range(0, xmax + 1, 20))
        ax.set_title(f"{book} ({n} records from legacy OCR, {e} wrong)", fontsize=6.8, color=INK, loc="left")
        ax.set_xlabel("records referred to review", color=INK)
        style(ax, "both")
    axes[0].set_ylabel("errors left in accepted set", color=INK)
    fig.subplots_adjust(left=0.06, right=0.725, top=0.89, bottom=0.2, wspace=1.38)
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
