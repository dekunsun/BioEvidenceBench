"""Unit tests for Stage 6 goal-oriented human review offline replay."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import goal_oriented_review_replay as gr  # noqa: E402


def test_observable_error_risk_never_reads_gold_columns() -> None:
    base = pd.Series(
        {
            "field": "taxon",
            "value": "BuLlMLS CiilLE.NSls",
            "v_norm": "bullmls ciille.nsls",
            "ocr_junk": True,
            "gbif_no_exact": True,
            "not_agreed": False,
            "gold_text": "BULIMUS CHILENSIS",
            "outcome": "fp_value_wrong",
            "error": True,
        }
    )
    flipped_gold = base.copy()
    flipped_gold["gold_text"] = "COMPLETELY_DIFFERENT"
    flipped_gold["outcome"] = "tp_value"
    flipped_gold["error"] = False

    counts = {("taxon", "bullmls ciille.nsls"): 1}
    assert gr.estimate_observable_error_risk(base, counts) == gr.estimate_observable_error_risk(
        flipped_gold, counts
    )


def test_dynamic_checklist_prioritizes_singleton_taxon_over_non_taxon_and_confirmed_duplicate() -> None:
    df = pd.DataFrame(
        [
            # Row 0: non-taxon with high error risk (person typo) -> 0 checklist impact
            {
                "page_id": 1,
                "i": 0,
                "field": "person",
                "value": "Howard vSauiiders",
                "v_norm": "howard vsauiiders",
                "g_norm": "howard saunders",
                "ocr_junk": True,
                "gbif_no_exact": False,
                "not_agreed": True,
                "outcome": "fp_value_wrong",
                "error": True,
                "p_err": 0.90,
            },
            # Row 1: already-confirmed multi-copy clean taxon
            {
                "page_id": 1,
                "i": 1,
                "field": "taxon",
                "value": "Turdidae",
                "v_norm": "turdidae",
                "g_norm": "turdidae",
                "ocr_junk": False,
                "gbif_no_exact": False,
                "not_agreed": False,
                "outcome": "tp_value",
                "error": False,
                "p_err": 0.12,
            },
            {
                "page_id": 1,
                "i": 2,
                "field": "taxon",
                "value": "Turdidae",
                "v_norm": "turdidae",
                "g_norm": "turdidae",
                "ocr_junk": False,
                "gbif_no_exact": False,
                "not_agreed": False,
                "outcome": "tp_value",
                "error": False,
                "p_err": 0.12,
            },
            # Row 3: singleton corrupted taxon -> highest checklist impact
            {
                "page_id": 1,
                "i": 3,
                "field": "taxon",
                "value": "Bulimics granulosus",
                "v_norm": "bulimics granulosus",
                "g_norm": "bulimus granulosus",
                "ocr_junk": False,
                "gbif_no_exact": True,
                "not_agreed": False,
                "outcome": "fp_value_wrong",
                "error": True,
                "p_err": 0.74,
            },
        ]
    )
    gold_taxa = {"turdidae", "bulimus granulosus"}
    gold_pairs: set[tuple[int, str, str]] = set()
    page_groups = {1: [0, 1, 2, 3]}

    chk_goal, _, _, stop_k = gr.replay_goal_taxon_checklist(df, gold_taxa, gold_pairs, page_groups)
    # Step 0 has {"turdidae", "bulimics granulosus"} -> TP=1, pred=2, gold=2 -> F1=0.50
    # Step 1 MUST pick Row 3 (singleton taxon) over Row 0 (person with p_err=0.90), reaching F1=1.0 in 1 review!
    assert abs(chk_goal[0] - 0.5) < 1e-6
    assert abs(chk_goal[1] - 1.0) < 1e-6
    assert stop_k == 1


def test_freeze_remains_intact() -> None:
    res = subprocess.run(
        [sys.executable, str(ROOT / "src" / "freeze.py"), "--verify"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0
    assert "Nothing frozen has changed" in res.stdout
