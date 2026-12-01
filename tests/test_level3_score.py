"""Tests for src/level3_score.py: union IoU of box sets."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from level3_score import union_iou  # noqa: E402


def test_identical_and_disjoint():
    assert union_iou([[0, 0, 10, 10]], [[0, 0, 10, 10]]) == 1.0
    assert union_iou([[0, 0, 10, 10]], [[20, 20, 30, 30]]) == 0.0
    assert union_iou([], [[0, 0, 10, 10]]) == 0.0


def test_half_overlap_and_oversized_box():
    assert abs(union_iou([[0, 0, 10, 10]], [[5, 0, 15, 10]]) - 50 / 150) < 1e-9
    assert abs(union_iou([[0, 0, 40, 10]], [[0, 0, 10, 10]]) - 0.25) < 1e-9   # 4x too wide fails


def test_union_of_two_line_segments():
    gold = [[50, 0, 100, 10], [0, 20, 40, 30]]          # value broken across two lines
    assert union_iou(gold, gold) == 1.0
    envelope = [[0, 0, 100, 30]]                         # one box over both lines
    assert abs(union_iou(envelope, gold) - 900 / 3000) < 1e-9
