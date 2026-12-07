"""Count the codes in the author's linker reading sheet (exploratory; DEVIATIONS.md, 2026-12-07).

    python src/summarise_link_trace.py

Reads the workbook the author delivered, archived unchanged in
results/linking_variants/trace_review/received/, and writes next to it:

    link_trace_coded_not_correct.csv   one row per link not scored correct, with her codes
    link_trace_coded_correct.csv       one row per link scored correct on the expert text
    SUMMARY.md                         counts per row and per printed name

Nothing here is a judgment: the two code columns and the remarks are copied as delivered (changes
the author decided afterwards are applied from link_trace_changes.csv, one logged row each), and
the outcome and the "read equals printed" columns are the facts already in the sheet. The script
also checks her name code against that fact column and lists any row where they disagree.

Her coding scheme (it replaces the eight reason columns the sheet proposed, which she left empty):
  name code     原文一致 (the name was read as printed) / 成功恢复 (damaged by the OCR, the model's
                note recovers it) / 未成功恢复 (damaged, not recovered)
  reason basis  作者说法 (the book's own statement) / 现代分类 (the model's statement about
                present-day taxonomy) / 两者都有 (both) / 无法判断 (cannot tell)
The relation between the model's answer and the gold link is the sheet's outcome column.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
import pandas as pd

from common import ROOT

DIR = ROOT / "results" / "linking_variants" / "trace_review"
DELIVERY = DIR / "received" / "2026-12-07_link_trace_review_author.xlsx"
MARKER = "followed_book_against_present_lists"   # the answer follows the book's view, against present-day lists
CHANGES = DIR / "link_trace_changes.csv"     # changes the author decided after delivery, one row each
NAME_CODES = ["原文一致", "成功恢复", "未成功恢复"]
BASIS_CODES = ["作者说法", "现代分类", "两者都有", "无法判断"]
EN = {"原文一致": "read as printed", "成功恢复": "damaged, recovered", "未成功恢复": "damaged, not recovered",
      "作者说法": "the book's statement", "现代分类": "present-day taxonomy", "两者都有": "both",
      "无法判断": "cannot tell", "": "(not coded)",
      "链接到另一个分类单元": "linked to another taxon", "只对到上级或下级阶元": "right taxon, other rank",
      "没有给出链接": "no link given (abstained)", "抽取阶段就没有这个名字": "name not extracted",
      "金标准为 ambiguous（不计分）": "gold ambiguous (not scored)",
      "专家转录": "expert", "现代OCR": "modern OCR", "旧OCR": "legacy OCR"}


def sheet(wb, title: str) -> pd.DataFrame:
    """A tab as delivered. Her columns sit after the sheet's own; the last 备注 is hers."""
    rows = list(wb[title].iter_rows(values_only=True))
    head = [(h or "").strip() for h in rows[0]]
    seen, cols = Counter(), []
    for h in head:                     # the sheet's empty 备注 and hers have the same header
        seen[h] += 1
        cols.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
    df = pd.DataFrame(rows[1:], columns=cols).dropna(how="all").fillna("")
    name = next(c for c in cols if "原名识别" in c)
    basis = next(c for c in cols if "理由依据" in c)
    return df.rename(columns={name: "name_code", basis: "reason_basis", "备注_2": "author_remark"})


def apply_changes(frames: dict[str, pd.DataFrame]) -> int:
    """Apply the logged changes to the copies made from the delivery (the delivery itself is never
    edited). Each change names the tab, the row id and the column, and must match the old value."""
    if not CHANGES.exists():
        return 0
    changes = pd.read_csv(CHANGES, keep_default_na=False, encoding="utf-8-sig")
    for _, c in changes.iterrows():
        df = frames[c["sheet"]]
        hit = df["编号"] == c["id"]
        if hit.sum() != 1 or df.loc[hit, c["column"]].iloc[0] != c["old"]:
            raise SystemExit(f"{CHANGES.name}: {c['id']} {c['column']} does not match the delivery")
        df.loc[hit, c["column"]] = c["new"]
    return len(changes)


def table(counter: Counter, order: list[str]) -> list[str]:
    keys = [k for k in order if counter.get(k)] + [k for k in counter if k not in order]
    return [f"| {EN.get(k, k)} ({k or '空'}) | {counter[k]} |" for k in keys]


def main() -> None:
    wb = openpyxl.load_workbook(DELIVERY)
    bad, good = sheet(wb, "未链接正确"), sheet(wb, "链接正确")
    bad[MARKER] = ""        # added after delivery; filled only from the change log
    n_changes = apply_changes({"未链接正确": bad, "链接正确": good})
    name_col = "书上印的名字（金标准文本）"
    proposed = [c for c in bad.columns[17:25]]
    left_empty = all((bad[c] == "").all() for c in proposed)
    verdicts = ["理由成立", "理由有误（答案对，理由不对）", "无法判断"]
    verdicts_empty = all((good[c] == "").all() for c in verdicts)

    keep = ["编号", "页", "文本版本", name_col, "这一版本里读到的名字", "读到的与印刷的一致",
            "你的金标准：现行学名", "模型给的现行学名", "模型弃权", "评分结果",
            "name_code", "reason_basis", MARKER, "author_remark"]
    bad[keep].to_csv(DIR / "link_trace_coded_not_correct.csv", index=False, encoding="utf-8-sig")
    good[["编号", "页", name_col, "你的金标准：现行学名", "模型给的现行学名",
          "name_code", "reason_basis", "author_remark"]].to_csv(
        DIR / "link_trace_coded_correct.csv", index=False, encoding="utf-8-sig")

    coded = bad[bad["name_code"] != ""]
    uncoded = bad[bad["name_code"] == ""]
    # fact check: her name code against the character comparison already in the sheet
    clash = coded[((coded["读到的与印刷的一致"] == "是") != (coded["name_code"] == "原文一致"))]

    L = ["# The author's reading of the LLM linker's stated reasons (exploratory)", "",
         f"Written by `python src/summarise_link_trace.py` from `received/{DELIVERY.name}`, the workbook",
         "the author delivered on 2026-12-07 (archived unchanged). Logged in `DEVIATIONS.md`.", "",
         "**What this is.** Failure-mode discovery on one book, one model and one run per text version:",
         f"{len(coded)} links not scored correct ({coded[name_col].nunique()} printed names) and "
         f"{len(good)} links scored correct on the expert text.",
         "It is not an estimate of how often each failure happens; no percentage should be quoted.",
         "The model's note is one stated sentence, not a reasoning trace.", "",
         "**Who did what** (the author, 2026-12-07): the codes and remarks are the author's own. Before",
         "coding she asked the AI assistant (the same model family as the linker under review) how to fill",
         "the sheet; the three questions of the scheme were the assistant's suggestion, which she adopted,",
         "and for two names (*Paroaria cervicalis*, *Phylloscopus viridanus*) she stated her reading first",
         "and asked how to record it. The assistant filled in no code and no remark.", "",
         "**Her coding scheme.** Three questions per row: (1) was the printed name read as printed,",
         "recovered, or not recovered; (2) how the answer relates to her gold link, which is the sheet's",
         "outcome column; (3) whether the stated reason rests on the book's own statement, on a statement",
         "about present-day taxonomy, or on both. "
         + ("The eight reason columns the sheet proposed were left empty." if left_empty else
            "Some of the eight proposed reason columns were also used.")
         + (" On the correct tab the three verdict columns (reason sound / unsound / cannot tell) were"
            " left empty, so the soundness of the reasons was not judged." if verdicts_empty else ""), "",
         "## Links not scored correct", "",
         f"Coded: {len(coded)} rows. Not coded: {len(uncoded)} rows "
         f"({', '.join(f'{EN[k]} {v}' for k, v in Counter(uncoded['评分结果']).items())}).", "",
         "| Outcome (fact from the scorer) | Rows |", "|---|---|",
         *table(Counter(coded["评分结果"]), []), "",
         "| Name code | Rows |", "|---|---|", *table(Counter(coded["name_code"]), NAME_CODES), "",
         "| Reason basis | Rows |", "|---|---|", *table(Counter(coded["reason_basis"]), BASIS_CODES), "",
         "| Outcome | Name code | Reason basis | Rows | Row ids |", "|---|---|---|---|---|"]
    groups = defaultdict(list)
    for _, r in coded.iterrows():
        groups[(r["评分结果"], r["name_code"], r["reason_basis"])].append(r["编号"])
    for (o, n, b), ids in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        L.append(f"| {EN.get(o, o)} | {EN[n]} | {EN[b]} | {len(ids)} | {' '.join(ids)} |")

    marked = coded[coded[MARKER] != ""]
    L += ["", "### Marker added after delivery", "",
          "`" + MARKER + "`: the answer follows the book's own taxonomic view where present-day lists differ.",
          f"Marked on {marked[name_col].nunique()} name(s), {len(marked)} rows: "
          + ", ".join(f"*{n}* ({' '.join(g['编号'])})" for n, g in marked.groupby(name_col, sort=False)) + ".",
          "The other rows were not judged for this marker: blank means not judged, not 'no'. Each mark is a",
          f"logged row in `{CHANGES.name}`."]
    L += ["", "### Per printed name", "",
          "| Printed name | Her gold link | Version: model's answer → outcome · name code · reason basis |",
          "|---|---|---|"]
    for name, g in coded.groupby(name_col, sort=False):
        cells = [f"{EN[r['文本版本']]}: {r['模型给的现行学名'] or '(abstained)'} → {EN.get(r['评分结果'])} · "
                 f"{EN[r['name_code']]} · {EN[r['reason_basis']]}" for _, r in g.iterrows()]
        L.append(f"| *{name}* | *{g['你的金标准：现行学名'].iloc[0]}* | {'<br>'.join(cells)} |")

    L += ["", "### Check against the sheet's facts", "",
          "Her name code against the character comparison in the sheet ('read equals printed'): "
          + ("no row disagrees." if clash.empty else "rows that disagree: " + " ".join(clash["编号"]) + "."),
          "", "## Links scored correct (expert text)", "",
          "| Reason basis | Rows |", "|---|---|", *table(Counter(good["reason_basis"]), BASIS_CODES), "",
          "| Name code | Rows |", "|---|---|", *table(Counter(good["name_code"]), NAME_CODES), "",
          "Her remarks, one per row, are in `link_trace_coded_not_correct.csv` and",
          "`link_trace_coded_correct.csv` (column `author_remark`), copied as delivered"
          + (f", except {n_changes} change(s) she decided afterwards, each logged in `{CHANGES.name}`." if n_changes
             else "."), ""]
    (DIR / "SUMMARY.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
