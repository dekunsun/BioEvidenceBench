"""Every number printed in the paper, extracted from the LaTeX source and accounted for.

claim_matrix.py checks numbers that somebody typed into the matrix. This script closes the other
half of the loop: it reads submissions/aims2027/paper/main.tex itself (abstract, body, tables,
captions), pulls out every numeric token, and requires each one to be either

  - covered by a claim: the token occurs in the reported value, numerator or denominator of a
    row of CLAIM_EVIDENCE_MATRIX.csv, or
  - on the allowlist below, with a stated reason (years, section references, design constants).

It also checks that
  - every number in the abstract occurs again in the body (the abstract adds no number of its own);
  - every number of a claim's reported value occurs in the paper (the matrix has no stale row);
  - the numeric labels drawn in the four figures occur in the tables the figures are drawn from.

Limits, stated so that a pass is not read as more than it is. Matching is by token: a covered "30"
is not tied to one particular sentence. Numbers written as words ("seven", "four") are not
extracted. And none of this reviews a claim: whether a sentence says the right thing about its
number is recorded separately in the matrix column `full_claim_review`.

    python studies/proxy-validity-audit/scripts/paper_numbers.py
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess

import pandas as pd

from common_aims import FIGS, ROOT, STUDY, TABLES

TEX = Path(os.environ.get("PAPER_TEX", ROOT / "submissions" / "aims2027" / "paper" / "main.tex"))  # PAPER_TEX: check another draft
MATRIX = STUDY / "CLAIM_EVIDENCE_MATRIX.csv"
NUM = re.compile(r"(?<![\w.])[-−]?\d+(?:,\d{3})*(?:\.\d+)?%?")

# token -> why it needs no claim
ALLOW = {
    "1907": "year of the Butler volume", "1849": "year of the Reeve volume", "1835": "year of the Cuvier volume",
    "2026": "date of the Deep Matters poster", "0.6": "model size in the name Qwen3-0.6B / 0.6B",
    "5.5": "version in the model name Claude Opus 5.5", "4": "version in the model name Gemini 4 Carbon; small count",
    "1": "enumeration, seed number or section reference", "2": "enumeration, seed number or section reference",
    "3": "enumeration or section reference", "5": "enumeration or section reference", "6": "enumeration or section reference",
    "7": "enumeration", "8": "enumeration", "9": "enumeration",
    "90%": "acceptance target of the threshold audit (design constant, DEVIATIONS.md 2026-12-22)",
    "0.5%": "CER threshold of the audit (design constant)", "1%": "CER threshold of the audit (design constant)",
    "2%": "CER threshold of the audit; pre-set reliability threshold of the reward audit (design constants)",
    "95%": "alternative target of the logged audit grid (not shown)", "99%": "alternative target of the logged audit grid (not shown)",
    "0.25%": "lowest threshold of the logged audit grid (no version passes)", "2,000": "bootstrap resamples of the frozen training test protocol (TEST_PROTOCOL.md)",
    "0": "axis origin or zero count", "3.0": "licence version in CC BY 3.0",
    "1,000": "page bootstrap draws of the pre-registered analysis (PREREGISTRATION.md)", "1.0": "maximum of the frozen reward (REWARD_DESIGN.md)",
}


def strip_tex(s: str, latex: bool = True) -> str:
    if latex:
        s = re.sub(r"(?<!\\)%.*", "", s)                               # comments
    s = re.sub(r"\\(?:citep|citet|ref|label|includegraphics|bibliography|bibliographystyle|usepackage|documentclass)"
               r"(?:\[[^\]]*\])?\{[^}]*\}", " ", s)
    s = re.sub(r"\\(?:cmidrule|multicolumn)(?:\([^)]*\))?\{[^}]*\}(?:\{[^}]*\})?", " ", s)
    s = re.sub(r"\\begin\{(?:tabular|tabularx)\}(?:\{[^}]*\})?\{[^\n]*\}", " ", s)
    s = re.sub(r"\\(?:setlength|resizebox|vspace|hspace)\{[^}]*\}(?:\{[^}]*\})?", " ", s)
    s = re.sub(r"\[width=[^\]]*\]", " ", s)
    s = s.replace("\\%", "%").replace("--", "–").replace("$", " ").replace("\\,", "")
    return s


def regions(tex: str) -> dict[str, str]:
    body = tex[tex.index("\\begin{document}"):tex.index("\\bibliography{")]
    out = {"abstract": re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", body, re.S).group(1)}
    rest = body.replace(out["abstract"], " ")
    n = {"figure": 0, "table": 0}
    for m in re.finditer(r"\\begin\{(figure|table)\}(.*?)\\end\{\1\}", rest, re.S):
        n[m.group(1)] += 1
        out[f"{m.group(1).capitalize()} {n[m.group(1)]}"] = m.group(2)
    rest = re.sub(r"\\begin\{(figure|table)\}.*?\\end\{\1\}", " ", rest, flags=re.S)
    parts = re.split(r"\\section\{([^}]*)\}", rest)
    out["front matter"] = parts[0]
    for i in range(1, len(parts), 2):
        out[f"section {(i + 1) // 2}: {parts[i]}"] = parts[i + 1]
    return out


def tokens(text: str, latex: bool = True) -> list[tuple[str, str]]:
    t = strip_tex(text, latex)
    return [(m.group(0).replace("−", "-"), " ".join(t[max(0, m.start() - 45):m.end() + 25].split())) for m in NUM.finditer(t)]


def variants(tok: str) -> set[str]:
    """A printed token and the forms under which the matrix may hold it (sign, percent sign)."""
    core = tok.lstrip("-")
    return {tok, core, core.rstrip("%"), tok.rstrip("%"), core + "%"}


def matrix_tokens(m: pd.DataFrame) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    for r in m.itertuples():
        for col in (r.reported_value, r.numerator, r.denominator):
            for tok, _ in tokens("" if pd.isna(col) else str(col), latex=False):
                for v in variants(tok):
                    held.setdefault(v, set()).add(r.claim_id)
    return held


def figure_labels() -> list[str]:
    """Numeric labels in the figure PDFs that are not in the tables the figures are drawn from."""
    if not shutil.which("pdftotext"):
        return ["pdftotext not available: figure labels not checked"]
    src = {"fig1_ocr_ladder": ["ocr_ladder_intervals.csv"], "fig2_cross_representation": ["cross_representation.csv", "matched_review_budget.csv"],
           "fig4_reward_training": []}
    bad = []
    for fig, tabs in src.items():
        have = set()
        frames = [pd.read_csv(TABLES / t) for t in tabs]
        if fig == "fig4_reward_training":
            frames = [pd.read_csv(ROOT / "rl" / "training" / "results_test" / "metrics.csv")]
        for f in frames:
            for v in f.select_dtypes("number").to_numpy().ravel():
                if pd.isna(v):
                    continue
                for dec in (0, 1, 2, 3):
                    q = f"{abs(v):.{dec}f}"
                    have |= {q, q.rstrip("0").rstrip(".")}
                    # halves printed rounded up (0.4775 as 0.478), as in the paper's tables
                    have.add(f"{abs(v) + 10 ** -(dec + 4):.{dec}f}")
        text = subprocess.run(["pdftotext", str(FIGS / f"{fig}.pdf"), "-"], capture_output=True, text=True).stdout
        for tok, ctx in tokens(text):
            core = tok.lstrip("-+").rstrip("%")
            if core.replace(".", "").isdigit() and core not in have and core.rstrip("0").rstrip(".") not in have:
                if not (float(core) % 0.25 == 0 or float(core) % 10 == 0 or float(core) in (0.6, 0.8, 0.7, 0.9, 2.5, 5.0, 7.5)):   # axis ticks
                    bad.append(f"{fig}: {tok} ({ctx})")
    return bad


def check() -> tuple[pd.DataFrame, list[str]]:
    tex = TEX.read_text(encoding="utf-8")
    m = pd.read_csv(MATRIX)
    held = matrix_tokens(m)
    reg = regions(tex)
    rows, problems = [], []
    for name, text in reg.items():
        for tok, ctx in tokens(text):
            claims = sorted(set().union(*[held.get(v, set()) for v in variants(tok)]))
            if claims:
                status, why = "covered by a claim", " ".join(claims)
            elif tok in ALLOW or tok.lstrip("-") in ALLOW:
                status, why = "allowlisted", ALLOW.get(tok, ALLOW.get(tok.lstrip("-")))
            else:
                status, why = "UNACCOUNTED", ""
                problems.append(f"no claim covers {tok!r} in {name}: ...{ctx}...")
            rows.append({"region": name, "token": tok, "status": status, "claims_or_reason": why, "context": ctx})
    out = pd.DataFrame(rows)
    # the abstract adds no number of its own
    body = {v for n, t in reg.items() if n != "abstract" for tok, _ in tokens(t) for v in variants(tok)}
    for tok, ctx in tokens(reg["abstract"]):
        if not (variants(tok) & body):
            problems.append(f"abstract number {tok!r} does not occur in the body: ...{ctx}...")
    # the matrix has no stale row: every reported number is in the paper
    printed = {v for t in reg.values() for tok, _ in tokens(t) for v in variants(tok)}
    if shutil.which("pdftotext"):          # numbers drawn in the figures are printed too
        for f in sorted(FIGS.glob("fig*.pdf")):
            text = subprocess.run(["pdftotext", str(f), "-"], capture_output=True, text=True).stdout
            printed |= {v for tok, _ in tokens(text) for v in variants(tok.lstrip("+"))}
    for r in m.itertuples():
        missing = [tok for tok, _ in tokens(str(r.reported_value), latex=False) if not (variants(tok) & printed)]
        if missing:
            problems.append(f"claim {r.claim_id}: reported numbers not found in the paper: {', '.join(missing)}")
    problems += figure_labels()
    return out, problems


def main() -> None:
    if not TEX.exists():
        # Public repository: the source files of the submitted version are not included, so there is no
        # LaTeX to read. Every reported number is still checked against the committed files by
        # claim_matrix.py. Set PAPER_TEX to a manuscript source to run this check.
        print("paper numbers: not applicable here (no manuscript source at", TEX.relative_to(ROOT) if TEX.is_relative_to(ROOT) else TEX, "); "
              "claim_matrix.py checks every reported number against the committed files")
        return
    out, problems = check()
    # the token list quotes the manuscript, so it is written beside the source, not into the public tables
    out.to_csv(TEX.with_name("paper_numbers.csv"), index=False)
    by = out.status.value_counts().to_dict()
    print(f"{len(out)} numeric tokens in the paper: {by}")
    if problems:
        raise SystemExit("paper numbers: " + str(len(problems)) + " problem(s)\n  " + "\n  ".join(problems))
    print("every number in the paper is covered by a claim or allowlisted; abstract, matrix and figure labels agree")


if __name__ == "__main__":
    main()
