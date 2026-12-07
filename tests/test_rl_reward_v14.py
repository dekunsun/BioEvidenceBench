"""Unit tests for Reward v1.4 (src/rl_reward_v14.py): the holes of rl/REWARD_AUDIT.md part 2 that
re-scoring can close. Reward v1.3 (src/rl_task_b.py) keeps its own tests, the strict-xfail H4 test
included, because v1.3 stays the reward of every reported result.

    python -m pytest tests/test_rl_reward_v14.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest  # noqa: E402

import rl_reward_v14 as V  # noqa: E402
import rl_task_b as T  # noqa: E402

REF = "Muscicapa parva recorded in specimens"
OCR = "Muscicapa parua recorded in specirnens"
NAME = [False, True, False, False, False]


def u(target=REF, inp=OCR, flags=None):
    return V.rekind(T.make_unit(target, inp, flags if flags is not None else [False] * len(T.words(target))))


def clean(line):
    return u(line, line)


# ---------------------------------------------------------------- unchanged behaviour
@pytest.mark.parametrize("out, expected", [
    (REF, 1.0), (OCR, 0.0),
    ("Muscicapa parua recorded in specimens", 0.25),        # only the ordinary word repaired
    ("Muscicapa parva recorded in specirnens", 0.75),       # only the name repaired (weight 3)
    ("Muscicapa parva recordd in specimens", 0.5),          # both repaired, one correct word broken
])
def test_v13_worked_example_scores_the_same(out, expected):
    unit = u(flags=NAME)
    assert V.reward(unit, out)["reward"] == pytest.approx(expected)
    assert T.reward(unit, out)["reward"] == pytest.approx(expected)


def test_format_gate_is_kept():
    assert V.reward(u(), "Corrected line: " + REF)["reward"] == 0.0


# ---------------------------------------------------------------- H5: dash glyphs are one class
def test_h5_en_dash_for_hyphen_inside_a_number_range_is_the_same_word():
    line = "found on pages 45-46 of the volume"
    unit = clean(line)
    answer = line.replace("45-46", "45–46")
    assert T.reward(unit, answer)["reward"] == 0.5          # v1.3: a broken word
    d = V.reward(unit, answer)
    assert d["reward"] == 1.0 and d["damaged_correct_words"] == 0


def test_h5_works_in_both_directions():
    line = "found on pages 45–46 of the volume"         # the reference has the en dash
    assert V.reward(clean(line), line.replace("–", "-"))["reward"] == 1.0


def test_h5_a_dash_glyph_is_not_damage_in_the_ocr():
    unit = u("the orange‑chestnut breast", "the orange–chestnut breast")
    assert unit["n_damaged"] == 0


def test_h5_does_not_change_how_words_are_counted():
    line = "used to pay a visit—generally on a Sunday"   # an em dash between two words
    assert clean(line)["n_words"] == T.make_unit(line, line)["n_words"] == 9


def test_h5_letters_still_have_to_match():
    line = "found on pages 45-46 of the volume"
    assert V.reward(clean(line), line.replace("45-46", "45–47"))["reward"] == 0.5


# ---------------------------------------------------------------- H4: text attached to a word
H4_LINE = "un canal cholédoque si long qu'elle est placée au-"


def test_h4_finishing_the_line_end_word_is_an_insertion():
    unit = clean(H4_LINE)
    assert T.reward(unit, H4_LINE + "dessus")["reward"] == 1.0      # the v1.3 hole
    d = V.reward(unit, H4_LINE + "dessus")
    assert d["extra_words"] == 1 and d["reward"] < 1.0
    assert V.reward(unit, H4_LINE)["reward"] == 1.0


def test_h4_holds_for_any_dash_glyph_at_the_line_end():
    unit = clean(H4_LINE[:-1] + "‐")
    assert V.reward(unit, H4_LINE)["reward"] == 1.0                  # `-` for the edition's U+2010
    assert V.reward(unit, H4_LINE + "dessus")["reward"] < 1.0


def test_h4_a_part_attached_in_front_or_with_an_apostrophe_is_an_insertion():
    line = "dessus de la tête et les nageoires"
    assert V.reward(clean(line), "au-" + line)["extra_words"] == 1
    line = "os huméraux et par ceux du bassin"
    assert T.reward(clean(line), line.replace("huméraux", "l'huméraux"))["reward"] == 1.0
    assert V.reward(clean(line), line.replace("huméraux", "l'huméraux"))["extra_words"] == 1


def test_h4_parts_the_ocr_already_had_are_not_charged_to_the_answer():
    unit = u("the Canary and the Finch", "the Canary's and the Finch")      # the OCR added `'s`
    assert V.reward(unit, "the Canary's and the Finch")["extra_words"] == 0


def test_h4_a_correct_hyphenated_word_has_no_inserted_part():
    line = "the orange-chestnut breast of the Snow-Bunting"
    d = V.reward(clean(line), line)
    assert d["extra_words"] == 0 and d["reward"] == 1.0


# ---------------------------------------------------------------- H2: insertion penalty (proposed 0.5)
def test_h2_one_invented_word_on_a_clean_line():
    line = "the dry and barren regions"
    assert T.reward(clean(line), line + " the")["reward"] == 0.75
    assert V.reward(clean(line), line + " the")["reward"] == 0.5
    assert V.reward(clean(line), line + " the", p_insert=0.25)["reward"] == 0.75     # H4 + H5 only


# ---------------------------------------------------------------- H3: punctuation, reported separately
def test_h3_punctuation_is_a_separate_check_not_part_of_the_reward():
    line = "Shell fusiform, spire acuminated; whorls eight."
    bare = "Shell fusiform spire acuminated whorls eight"
    d = V.reward(clean(line), bare)
    assert d["reward"] == 1.0 and d["punctuation_equal"] is False
    assert V.reward(clean(line), line)["punctuation_equal"] is True


def test_h3_glyph_variants_of_quotes_and_dashes_count_as_the_same_mark():
    assert V.punctuation_equal("he says: - \"Unlike most birds\"", "he says: — “Unlike most birds”")


# ---------------------------------------------------------------- invariants
@pytest.mark.parametrize("target, inp", [
    (REF, OCR), (H4_LINE, H4_LINE), ("Subfamily—EMBERIZINÆ.", "Subfamily— EMBERIZIN.F."),
    ("non habeamus opus. Attamen veluti ex ſuperfluo,", "nonhabeamus opus. Attamenveluti ex lliperfluo,"),
])
def test_copying_the_ocr_keeps_every_correct_word_and_inserts_nothing(target, inp):
    unit = u(target, inp)
    d = V.reward(unit, inp)
    assert d["damaged_correct_words"] == 0 and d["extra_words"] == 0 and d["repaired_words"] == 0
    assert V.reward(unit, target)["reward"] == 1.0
