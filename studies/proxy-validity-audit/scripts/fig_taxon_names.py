"""Figure: what the four Butler OCR versions under 0.5% CER keep of the taxon names, read three ways.

    python studies/proxy-validity-audit/scripts/fig_taxon_names.py
    -> studies/proxy-validity-audit/figures/fig5_taxon_names.{pdf,png}

Exploratory. Left: per version, the share of the 43 taxon-name mentions intact character for character,
the share intact once the ligatures are spelled out, and the share of the 29 distinct names with every
mention intact. Right: the 65 lost version-by-mention pairs by what a GBIF name-only look-up returns.
Reads tables/threshold_per_system.csv, tables/name_level.csv and tables/name_resolution.csv; calls nothing.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
T, OUT = HERE / "tables", HERE / "figures"
C = {"exact": "#b23b3b", "folded": "#d9a441", "names": "#1f8683", "same": "#1f8683", "diff": "#b23b3b", "na": "#9aa3ad"}


def main() -> None:
    t = pd.read_csv(T / "threshold_per_system.csv")
    t = t[(t.book == "Butler") & (t.pages_used == "all pages") & t["passes_0.5%"]].set_index("ocr")
    n = pd.read_csv(T / "name_level.csv").query("left_out == 0").set_index("ocr")
    order = t.sort_values("taxon_kept_exact").index.tolist()
    r = pd.read_csv(T / "name_resolution.csv")
    v = r.nomenclatural_verdict
    same = int(r[v == "same taxon"].version_mention_pairs.sum())
    diff = int(r[v.str.startswith(("a different", "no match"))].version_mention_pairs.sum())
    na = int(r[v.str.startswith("not testable")].version_mention_pairs.sum())

    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.05), gridspec_kw={"width_ratios": [2.9, 1], "wspace": 0.08})
    w = 0.26
    series = [("exact", "mentions intact, exact characters (of 43)", lambda o: (int(t.loc[o, "taxon_kept_exact"]), 43)),
              ("folded", "mentions intact, ligatures spelled out (of 43)", lambda o: (int(t.loc[o, "taxon_kept_folded"]), 43)),
              ("names", "distinct names with every mention intact (of 29)", lambda o: (int(n.loc[o, "names_with_every_mention_kept"]), 29))]
    for i, (key, label, get) in enumerate(series):
        for j, o in enumerate(order):
            k, den = get(o)
            a.bar(j + (i - 1) * w, 100 * k / den, w * 0.92, color=C[key], label=label if j == 0 else None)
            a.text(j + (i - 1) * w, 100 * k / den + 1.2, str(k), ha="center", va="bottom", fontsize=7.5)
    a.axhline(90, ls="--", lw=0.9, color="#444")
    a.text(-0.45, 91.5, "90%", fontsize=7.5, color="#444", ha="left")
    a.set_xticks(range(len(order)), order)
    a.set_xlim(-0.5, len(order) - 0.5); a.set_ylim(0, 100); a.set_ylabel("taxon names kept (%)")
    a.legend(frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, borderaxespad=0.2, handlelength=1.2)
    bottom = 0
    for key, k, label in [("same", same, "same taxon"), ("diff", diff, "different taxon or no match"), ("na", na, "not testable")]:
        b.bar(0, k, bottom=bottom, color=C[key], width=0.5)
        b.text(0, bottom + k / 2, str(k), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        b.text(0.33, bottom + k / 2, label, ha="left", va="center", fontsize=7.5)
        bottom += k
    b.set_xlim(-0.6, 2.4); b.set_ylim(0, bottom); b.axis("off")
    b.text(-0.25, bottom + 2, f"The {bottom} losses, by what a\nname look-up returns", fontsize=7.5, va="bottom", ha="left")
    OUT.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"fig5_taxon_names.{ext}", dpi=300, bbox_inches="tight")
    print(order, same, diff, na)


if __name__ == "__main__":
    main()
