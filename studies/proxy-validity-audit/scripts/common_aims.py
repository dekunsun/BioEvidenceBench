"""Shared paths and helpers for the proxy-validity audit (exploratory, DEVIATIONS.md 2026-12-22).

Every script here reads committed result files and imports the project's own scoring functions
from src/; none calls a model. Run from the repository root, e.g.
    python studies/proxy-validity-audit/scripts/ocr_ladder_intervals.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
STUDY = ROOT / "studies" / "proxy-validity-audit"
TABLES = STUDY / "tables"
FIGS = STUDY / "figures"
TABLES.mkdir(parents=True, exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)
GOLD_TEST = ROOT / "gold" / "gold_mentions_gloria_test.csv"
FROZEN_OPUS_RUN = "20261119-2052_claude-opus-5-5_test_batch"
SEED = 20261219
BOOKS = ["Butler", "Reeve"]


def ocr_name(version: str) -> str:
    """Text-version name of a run -> OCR name used in results/ocr_ladder/ (as src/ocr_ladder_downstream.py)."""
    v = version.removeprefix("modern_")
    return {"legacy": "legacy (BHL)", "lighton-ocr3-0p8b": "lighton-ocr3-0.8b",
            "mistral-ocr-openrouter": "mistral-ocr (OpenRouter)"}.get(v, v)
