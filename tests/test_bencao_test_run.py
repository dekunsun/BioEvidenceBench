"""Delivery -> gold rows for the Bencao gangmu test set (src/bencao_test_run.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bencao_test_run import gold_rows  # noqa: E402
import bencao_test_run as btr  # noqa: E402

LINES = ["陶𢎞景曰河西上", "郡今不復通市"]          # 𢎞 is outside the basic plane: offsets count characters, not UTF-16 units


def test_offsets_follow_the_dev_gold_convention():
    rows = gold_rows("x", LINES, [{"l": 1, "s": 4, "t": "河西", "f": "locality", "p": False},
                                  {"l": 1, "s": 0, "t": "陶𢎞景", "f": "person", "p": True}])
    text = "\n".join(LINES)
    assert [(r["text"], r["start"], r["end"]) for r in rows] == [("陶𢎞景", 0, 3), ("河西", 4, 6)]
    assert all(text[r["start"]:r["end"]] == r["text"] for r in rows)
    assert rows[0]["adjudication"] == "expert_pending" and rows[1]["adjudication"] == ""


def test_name_split_by_a_column_break_is_one_row_with_the_break_inside():
    (r,) = gold_rows("x", LINES, [{"l": 1, "s": 6, "t": "上\n郡", "f": "locality", "p": False}])
    assert (r["line"], r["start"], r["end"]) == (1, 6, 9)         # as 上郡 on dev page 036-1b: end counts the break


def test_a_label_that_is_not_at_its_place_stops_the_import():
    with pytest.raises(SystemExit):
        gold_rows("x", LINES, [{"l": 1, "s": 5, "t": "河西", "f": "locality", "p": False}])


def test_overlapping_labels_stop_the_import():
    with pytest.raises(SystemExit):
        gold_rows("x", LINES, [{"l": 1, "s": 0, "t": "陶𢎞景", "f": "person"}, {"l": 1, "s": 1, "t": "𢎞景", "f": "person"}])


def test_place_list_folds_glyphs_crosses_lines_and_takes_next_free():
    lines = ["許𦙍宗曰黄耆防風黄耆", "口噤〓宗生附", "子末"]
    rows = [["1", "許胤宗", "人名"], ["1", "黃耆", "药名"], ["1", "黃耆", "药名+需专家"],
            ["2", "胤宗", "人名"], ["2–3", "生附子", "药名"], ["", "", ""]]
    got = btr.place_list("x", lines, rows)
    assert [(b["l"], b["s"], b["t"], b["f"], b["p"]) for b in got] == [
        (1, 0, "許𦙍宗", "person", False), (1, 4, "黄耆", "taxon", False), (1, 8, "黄耆", "taxon", True),
        (2, 2, "〓宗", "person", False), (2, 4, "生附\n子", "taxon", False)]


def test_place_list_refuses_text_not_in_line():
    import pytest
    with pytest.raises(SystemExit):
        btr.place_list("x", ["天麻"], [["1", "赤箭", "药名"]])
