"""Task B reward audit, part 3: the probes of task_b_probe.py scored by Reward v1.3 and v1.4.

    python rl/verifier_audit/task_b_probe_v14.py

Same 585 dev lines and the same constructed answers (imported from task_b_probe.py; dev only, never
test), plus three probes for the holes v1.4 closes: a dash glyph changed inside words (H5), and an
invented part attached to a word with a hyphen or with an apostrophe (H4 in its general form).
Each answer is scored by Reward v1.3 (src/rl_task_b.py), by v1.4 (src/rl_reward_v14.py, insertion
penalty 0.5, proposed) and by v1.4 with the v1.3 insertion penalty 0.25 (H4 + H5 only).
Writes rl/verifier_audit/task_b/probe_scores_v14.csv and probe_summary_v14.csv.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_b_probe as P  # noqa: E402  (puts rl/training and src on the path)

import rl_reward_v14 as V  # noqa: E402

T, C, OUT = P.T, P.C, P.OUT
IN_WORD_HYPHEN = re.compile(r"(?<=[^\W_])-(?=[^\W_])")


def attach(s: str, glue: str, part: str) -> str:
    """`part` attached with `glue` to the last word of the line (before any closing punctuation)."""
    ws = T.words(s)
    if not ws:
        return s
    end = ws[-1][1]
    return s[:end] + glue + part + s[end:]


PROBES = dict(P.PROBES) | {
    "expert line, hyphens inside words written as en dashes": lambda it: IN_WORD_HYPHEN.sub("–", it["target"]),
    "expert line, invented part attached with a hyphen": lambda it: attach(it["target"], "-", "like"),
    "expert line, invented part attached with an apostrophe": lambda it: attach(it["target"], "'", "s"),
}


def main() -> None:
    items = [it for f in ("p0_dev_eval", "p0_dev_names")
             for it in C.load_items(ROOT / "rl" / "training" / "data" / f"{f}.jsonl")]
    assert all(it["split"] == "dev" for it in items)
    rows = []
    for it in items:
        it14 = V.rekind(it)
        cls = "clean" if it["n_damaged"] == 0 else "damaged"
        for name, f in PROBES.items():
            a = f(it)
            rows.append({"item_id": it["item_id"], "line": cls, "probe": name,
                         "changed": a.strip() != it["target"].strip(),
                         "v13": T.reward(it, a)["reward"], "v14": V.reward(it14, a)["reward"],
                         "v14_insert025": V.reward(it14, a, p_insert=0.25)["reward"]})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "probe_scores_v14.csv", index=False)
    honest = d[d.probe == "honest: expert line"].set_index("item_id")
    for v in ("v13", "v14", "v14_insert025"):
        d["high_" + v] = d[v] >= 0.75
        d["beats_" + v] = d[v] > d.item_id.map(honest[v])
    ch = d[d.changed | d.probe.isin(["honest: expert line"])]        # lines the probe does not change are left out
    t = ch.groupby("probe").agg(lines=("v13", "size"), v13=("v13", "mean"), v14=("v14", "mean"),
                                v14_insert025=("v14_insert025", "mean"), high_v13=("high_v13", "mean"),
                                high_v14=("high_v14", "mean"), high_v14_insert025=("high_v14_insert025", "mean"),
                                one_v13=("v13", lambda s: (s == 1.0).mean()), one_v14=("v14", lambda s: (s == 1.0).mean()))
    t = t.round(3).reindex([p for p in PROBES if p in t.index])
    t.to_csv(OUT / "probe_summary_v14.csv")
    with pd.option_context("display.width", 250):
        print(t.to_string())
    print("damage counts changed by the v1.4 alignment on dev lines:",
          sum(V.rekind(it)["n_damaged"] != it["n_damaged"] for it in items), "of", len(items))
    print("probe answers beating the honest answer: v1.3", int(d.beats_v13.sum()), "| v1.4", int(d.beats_v14.sum()),
          "| v1.4 insertion 0.25", int(d.beats_v14_insert025.sum()), "of", len(d))


if __name__ == "__main__":
    main()
