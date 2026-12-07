"""Reward v1.4 for task B (OCR line repair): Reward v1.3 with the scoring holes of
rl/REWARD_AUDIT.md part 2 closed where re-scoring can close them. Library module (no main).

`src/rl_task_b.py` (Reward v1.3, the reward of every reported module-7b result) is not changed;
this module imports it and replaces three pieces. Used so far only to re-score saved answers
(`rl/training/rescore_v14.py`); no model has been trained with it.

What changes against v1.3

  H5  dash glyphs    `- ‐ ‑ ‒ – — −` are one character class when a word is compared (decided by
                     the author, 2026-11-21): `45-46` and `45–46` are the same word, in the
                     reference, the OCR input and the answer. Tokenisation is unchanged (only `-`
                     joins the parts of a word), so word counts stay as in v1.3.
  H4  attached text  an answer token is split into its parts (runs of letters or digits); a part
                     whose characters align to no letter or digit of the reference is an inserted
                     word. v1.3 looked at the whole token, so `au-dessus` for the reference `au-`
                     (line-end hyphen), or `l'homme` for `homme`, added letters for free.
  H2  insertion      an inserted word costs `PENALTY_INSERT` = 0.5, the same as a broken word
                     (v1.3: 0.25). Decided by the author on 2026-12-07 ("1、2 都按你的建议").
                     `reward(..., p_insert=0.25)` gives H4 + H5 only, for comparison.
  H3  punctuation    not in the reward (the author, 2026-12-07: it stays a separate check, because
                     no punctuation rule has been defined). `punctuation_equal` reports whether
                     the punctuation marks are the same, in the same order.

Not addressed: H1 (copying a damaged line is a safe floor). It is not a scoring bug and cannot be
tested by re-scoring; it needs a training run.
"""
from __future__ import annotations

import re
from collections import Counter

from rapidfuzz.distance import Levenshtein

import rl_task_b as T
from score import map_span

VERSION = "v1.4"
PENALTY_BROKEN = 0.5
PENALTY_INSERT = 0.5          # H2, decided by the author 2026-12-07; v1.3 used 0.25
DASHES = "‐‑‒–—−"      # ‐ ‑ ‒ – — − (the ASCII hyphen is the class's name)
_FOLD = str.maketrans({c: "-" for c in DASHES})
_PART = re.compile(r"[^\W_]+")
# quotation marks and apostrophes are folded for the punctuation check only (glyph, not spelling)
_QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
                         "‘": "'", "’": "'", "‚": "'"})


def fold_dash(s: str) -> str:
    """Every dash glyph written as `-` (one character for one, so offsets survive)."""
    return (s or "").translate(_FOLD)


def word_status(ref: str, other: str) -> tuple[list[dict], float]:
    """`rl_task_b.word_status` with dash glyphs compared as one class (H5). Same rows and keys."""
    fr, fo = fold_dash(ref), fold_dash(other)
    cmap = T._cmap(fr, fo)
    cov = sum(1 for c in cmap if c >= 0) / max(1, len(cmap))
    rows = []
    for a, b, w in T.words(ref):
        sp = map_span(cmap, a, b)
        got = other[sp[0]:sp[1]] if sp else ""
        whole = bool(sp) and T._whole(other, sp[0], sp[1])
        fg, fw = fold_dash(got), fold_dash(w)
        rows.append({"start": a, "end": b, "word": w, "aligned": got, "span": sp,
                     "ok": whole and fg == fw,
                     "ok_reading": whole and fg.replace("ſ", "s") == fw.replace("ſ", "s"),
                     "ok_case": whole and T.lower_keep(fg) == T.lower_keep(fw),
                     "ok_case_reading": whole and T._akey(fg) == T._akey(fw),
                     "case_differs": bool(got) and T._case_pattern(got) != T._case_pattern(w)})
    return rows, cov


def inserted_parts(text: str, ref: str) -> list[str]:
    """Parts of the words of `text` (runs of letters or digits) whose characters align to no
    letter or digit of `ref` (H4). `au-dessus` against the reference `au-` gives ['dessus']."""
    cmap = T._cmap(fold_dash(text), fold_dash(ref))
    out = []
    for m in _PART.finditer(text):
        sp = map_span(cmap, m.start(), m.end())
        if sp is None or not any(ch.isalnum() for ch in ref[sp[0]:sp[1]]):
            out.append(m.group())
    return out


def rekind(unit: dict) -> dict:
    """The same item with its damage counts decided by the v1.4 alignment (name flags kept)."""
    rows, _ = word_status(unit["target"], unit["input"])
    flags = unit.get("name_word_flags") or [False] * len(rows)
    kind = [T.word_kind(r) for r in rows]
    kind_r = [T.word_kind(r, reading=True) for r in rows]
    return unit | {"n_words": len(rows), "n_damaged": kind.count("damaged"),
                   "n_damaged_reading": kind_r.count("damaged"), "n_case_only": kind.count("case_only"),
                   "n_name_damaged": sum(k == "damaged" and f for k, f in zip(kind, flags)),
                   "damaged": [r["word"] for r, k in zip(rows, kind) if k == "damaged"],
                   "name_word_flags": flags}


def _score(unit, legacy_rows, out_rows, out, key, name_weight):
    """`rl_task_b._score` with the kept-damage test made on dash-folded tokens."""
    nocase = "ok_case_reading" if key == "ok_reading" else "ok_case"
    w_tot = w_ok = 0.0
    repaired = name_rep = name_dmg = broken = preserved = 0
    case_n = case_right = 0
    out_tokens = Counter(fold_dash(w) for _, _, w in T.words(out))
    ref_tokens = Counter(fold_dash(w) for _, _, w in T.words(unit["target"]))
    for leg_r, out_r, is_name in zip(legacy_rows, out_rows, unit["name_word_flags"]):
        kind = T.word_kind(leg_r, reading=key == "ok_reading")
        if kind == "case_only" or (kind == "damaged" and leg_r["case_differs"]):
            case_n += 1
            case_right += bool(out_r[key])
        if kind == "case_only":
            if out_r[nocase]:
                preserved += 1
            else:
                broken += 1
            continue
        if kind == "damaged":
            w = name_weight if is_name else 1.0
            w_tot += w
            name_dmg += is_name
            dmg = fold_dash(leg_r["aligned"])
            kept_damage = len(dmg) > 1 and dmg not in ref_tokens and out_tokens.get(dmg, 0) > 0
            hit = out_r[nocase] if leg_r["case_differs"] else out_r[key]
            if hit and not kept_damage:
                w_ok += w
                repaired += 1
                name_rep += is_name
        elif out_r[key]:
            preserved += 1
        else:
            broken += 1
    return w_tot, w_ok, repaired, name_rep, name_dmg, broken, preserved, case_n, case_right


def punctuation_marks(s: str, fold_quotes: bool = True) -> str:
    """The punctuation of a line, in order: every character that is not a letter, digit or space,
    with dash glyphs folded and, unless `fold_quotes` is off, quotation-mark glyphs folded (the OCR
    writes `"` where the edition has curly quotes; whether that is an error is the author's
    decision, so both counts are reported). Hyphens and apostrophes inside words count."""
    s = fold_dash(T.nfc(s))
    if fold_quotes:
        s = s.translate(_QUOTES)
    return "".join(c for c in s if not (c.isalnum() or c.isspace()))


def punctuation_equal(output, target: str, fold_quotes: bool = True) -> bool:
    return isinstance(output, str) and \
        punctuation_marks(output.strip(), fold_quotes) == punctuation_marks(target, fold_quotes)


def reward(unit: dict, output, name_weight: float = T.NAME_WEIGHT, p_broken: float = PENALTY_BROKEN,
           p_insert: float = PENALTY_INSERT) -> dict:
    """Reward v1.4. `unit` must come from `rekind` (damage counted by the v1.4 alignment). Same
    fields as `rl_task_b.reward`, plus the two punctuation checks (reporting only, not in the reward)."""
    target = unit["target"]
    reason = T.format_check(output, target)
    diag = {"reward": 0.0, "reward_reading": 0.0, "format_valid": not reason, "format_reason": reason,
            "integrity_valid": False, "alignment_valid": False, "clean_line": unit["n_damaged"] == 0,
            "damaged_words": unit["n_damaged"], "repaired_words": 0, "scientific_name_damaged": 0,
            "scientific_name_repairs": 0,
            "correct_words": unit["n_words"] - unit["n_damaged"] - unit.get("n_case_only", 0),
            "preserved_correct_words": 0, "damaged_correct_words": 0, "extra_words": 0,
            "penalty": 0.0, "weighted_repair_rate": None, "cer_diagnostic": None,
            "punctuation_equal": punctuation_equal(output, target),
            "punctuation_equal_exact_glyphs": punctuation_equal(output, target, fold_quotes=False)}
    if reason:
        return diag
    out = T.accept_fractions(T.nfc(output).strip(), target)
    diag["integrity_valid"] = 0.5 <= len(out) / max(1, len(target)) <= 1.5
    diag["cer_diagnostic"] = round(Levenshtein.normalized_distance(fold_dash(out), fold_dash(target)), 4)
    if not diag["integrity_valid"]:
        return diag
    legacy_rows, _ = word_status(target, unit["input"])
    out_rows, cov = word_status(target, out)
    diag["alignment_valid"] = cov >= 0.5
    if not diag["alignment_valid"]:
        return diag
    added = Counter(inserted_parts(out, target)) - Counter(inserted_parts(unit["input"], target))
    n_ins = sum(added.values())
    diag["extra_words"] = n_ins
    for key, field in (("ok", "reward"), ("ok_reading", "reward_reading")):
        (w_tot, w_ok, rep, name_rep, name_dmg, broken, preserved,
         _, _) = _score(unit, legacy_rows, out_rows, out, key, name_weight)
        pen = p_broken * broken + p_insert * n_ins
        base = (w_ok / w_tot) if w_tot else 1.0
        diag[field] = round(max(-1.0, min(1.0, base - pen)), 4)
        if key == "ok":
            diag.update({"repaired_words": rep, "scientific_name_repairs": name_rep,
                         "scientific_name_damaged": name_dmg, "damaged_correct_words": broken,
                         "preserved_correct_words": preserved, "penalty": round(pen, 4),
                         "weighted_repair_rate": round(base, 4) if w_tot else None})
    return diag
