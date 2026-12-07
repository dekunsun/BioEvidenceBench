"""Build the reading sheet for the LLM linker's records (exploratory; DEVIATIONS.md 2026-12-07).

    python src/make_link_trace_sheet.py
        -> results/linking_variants/trace_review/link_trace_review.xlsx (and a CSV per sheet)

The LLM linker of `src/link_variants.py` (exploratory, 2026-11-20) raised Butler's link recall from
0.59 to 0.91 on the expert text. What it stores per call is the name as read, the text it was shown,
its answer and a one-sentence note (`results/linking_variants/llm_calls.jsonl`): a stated reason,
not a full reasoning trace. Nobody has read those notes. This sheet lays them out for the author:

  sheet "未链接正确"  one row per link the LLM linker did not get right, per text version (expert,
                     modern OCR, legacy OCR), for the frozen Opus G1 test run. The rows whose gold
                     status is `ambiguous` (not scored) are listed last.
  sheet "链接正确"    one row per link scored correct on the expert text, to check whether the
                     stated reason is sound (a right answer can come with a wrong reason).

Everything shown is copied from existing files (gold links, linker outcomes, cached answers). The
tag columns and the notes are left EMPTY: the reasons are the author's judgment. Reads only
results and gold; writes nothing in gold/. No model is called.
"""
from __future__ import annotations

import json

import pandas as pd

from common import ROOT

OUT = ROOT / "results" / "linking_variants" / "trace_review"
RUN = "20261119-2052_claude-opus-5-5_test_batch"
VLABEL = {"expert": "专家转录", "modern_dots-mocr": "现代OCR", "legacy": "旧OCR"}
OLABEL = {"correct": "正确", "wrong_taxon": "链接到另一个分类单元", "partial_only": "只对到上级或下级阶元",
          "no_link": "没有给出链接", "not_extracted": "抽取阶段就没有这个名字", "ambiguous_gold": "金标准为 ambiguous（不计分）",
          "overclaim": "金标准未解决但模型给了链接", "correct_abstain": "正确地弃权"}
FAIL_TAGS = ["分类观点不同（拆分、合并、亚种是否独立）", "阶元不符（名字对，阶元不是印刷的阶元）", "OCR 损坏（读到的名字已经坏了）",
             "上下文或缩写理解错", "模型的分类学知识有误", "查库环节出错（模型给的名字对，GBIF 没对上）", "金标准需要复核", "其他（写在备注）"]
OK_TAGS = ["理由成立", "理由有误（答案对，理由不对）", "无法判断"]
WIDTH = 160           # characters of context shown on each side of the name


def shown_context(version: str, page_id: int, start: int, end: int) -> str:
    """The text around the name in this version, as the model was shown it (cut to WIDTH per side)."""
    from score import char_map, map_span, page_text
    import link_variants as lv
    expert, txt = page_text("expert", page_id), lv.version_text(version, page_id)
    span = map_span(char_map(expert, txt), start, end) or (0, 0)
    a, b = max(0, span[0] - WIDTH), min(len(txt), span[1] + WIDTH)
    return (txt[a:span[0]] + "【" + txt[span[0]:span[1]] + "】" + txt[span[1]:b]).replace("\n", " ⏎ ")


def rows_for(o: pd.DataFrame) -> list[dict]:
    out = []
    for r in o.itertuples():
        ans = json.loads(r.llm_answer) if isinstance(r.llm_answer, str) else {}
        read = r.name if isinstance(r.name, str) else ""
        gbif = "" if not isinstance(r.gbif_name, str) else \
            f"{r.gbif_name}（{r.gbif_match_type}, {r.gbif_rank}, {r.gbif_status}）"
        out.append({
            "页": int(r.page_id),
            "扫描页": f"https://www.biodiversitylibrary.org/page/{int(r.page_id)}",
            "文本版本": VLABEL[r.version],
            "书上印的名字（金标准文本）": r.text.replace("\n", " "),
            "这一版本里读到的名字": read.replace("\n", " "),
            "读到的与印刷的一致": "" if not read else "是" if " ".join(read.split()) == " ".join(r.text.split()) else "否",
            "模型看到的上下文（【】内是名字）": shown_context(r.version, int(r.page_id), int(r.start), int(r.end)) if read else "",
            "你的金标准：现行学名": r.accepted_name if isinstance(r.accepted_name, str) else "",
            "金标准状态": r.resolution_status, "印刷阶元": r.printed_rank,
            "模型给的现行学名": ans.get("accepted_name") or "", "模型给的阶元": ans.get("rank", ""),
            "模型弃权": "是" if ans.get("abstain") else "" if ans else "",
            "模型的说明（原文）": ans.get("note", ""),
            "按模型的名字查 GBIF 得到": gbif,
            "评分结果": OLABEL.get(r.outcome, r.outcome)})
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    o = pd.read_csv(ROOT / "results" / "linking_variants" / "outcomes.csv")
    o = o[(o.linker == "llm") & (o.run == RUN) & o.version.isin(VLABEL)].copy()
    o["v"] = o.version.map(list(VLABEL).index)
    o["amb"] = o.outcome.eq("ambiguous_gold")
    bad = o[o.outcome != "correct"].sort_values(["amb", "page_id", "start", "v"])
    good = o[(o.outcome == "correct") & (o.version == "expert")].sort_values(["page_id", "start"])

    fail = pd.DataFrame(rows_for(bad))
    fail.insert(0, "编号", [f"L{i + 1:02d}" for i in range(len(fail))])
    for t in FAIL_TAGS:
        fail[t] = ""
    fail["备注"] = ""
    ok = pd.DataFrame(rows_for(good)).drop(columns=["文本版本", "这一版本里读到的名字", "读到的与印刷的一致", "评分结果"])
    ok.insert(0, "编号", [f"C{i + 1:02d}" for i in range(len(ok))])
    for t in OK_TAGS:
        ok[t] = ""
    ok["备注"] = ""

    counts = bad.groupby(["version", "outcome"]).size()
    readme = pd.DataFrame({"说明": [
        "这张表做什么：LLM 链接器（探索性实验，2026-11-20）把 Butler 的学名链接召回率从 0.59 提到 0.91（专家转录）。"
        "它每次调用只留下：读到的名字、看到的上下文、给出的现行学名、一句说明。这些说明还没有人读过。",
        "注意：这是模型自己写的一句理由，不是完整的推理过程；理由写得通顺不等于它真是这样判断的。",
        f"表「未链接正确」：{len(bad)} 行。冻结的 Opus G1 测试运行里，LLM 链接器没有判为正确的每一条链接，"
        "按 专家转录 / 现代OCR / 旧OCR 三个文本版本分别列出（同一个名字在不同版本里可能各占一行，排在一起）。"
        "最后几行的金标准是 ambiguous，不计分，可以只看不标。",
        f"表「链接正确」：{len(ok)} 行。专家转录上判为正确的链接，用来看“答案对，理由是否也对”。现代OCR和旧OCR上判对的没有列出。",
        "怎么标：在右侧原因列里填“是”，可以多选；说不清的写在备注。原因列的名称只是建议的分类，可以改名、增加或合并。",
        "所有原因列和备注都是空的：原因由你判断，表里没有任何预填的判断。左侧各列都是从已有文件原样取出的事实。",
        "「读到的与印刷的一致」是字符比较的结果（空格和换行不计），不是判断。",
        "「按模型的名字查 GBIF 得到」是代码用模型给的名字去 GBIF 查到的记录（匹配类型、阶元、状态）；评分用的是这条记录的 key。",
        "评分结果的含义：链接到另一个分类单元 = 查到的记录不是金标准的分类单元；只对到上级或下级阶元 = 例如金标准是种、模型给了亚种；"
        "没有给出链接 = 模型弃权或查不到；抽取阶段就没有这个名字 = 这个版本里模型没抽到这个名字，链接器没有被调用。",
        "各版本没判对的数量（评分结果 × 版本）：" + "；".join(f"{VLABEL[v]} {OLABEL[k]} {n}" for (v, k), n in counts.items()),
        "标完把这个文件发回来即可。收到后原样存档，再统计。"]})

    with pd.ExcelWriter(OUT / "link_trace_review.xlsx", engine="openpyxl") as xw:
        readme.to_excel(xw, sheet_name="先看这里", index=False)
        fail.to_excel(xw, sheet_name="未链接正确", index=False)
        ok.to_excel(xw, sheet_name="链接正确", index=False)
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
        wb = xw.book
        wb["先看这里"].column_dimensions["A"].width = 130
        for c in wb["先看这里"]["A"]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        widths = {"编号": 6, "页": 9, "扫描页": 14, "文本版本": 9, "书上印的名字（金标准文本）": 22, "这一版本里读到的名字": 22,
                  "读到的与印刷的一致": 8, "模型看到的上下文（【】内是名字）": 60, "你的金标准：现行学名": 22, "金标准状态": 10,
                  "印刷阶元": 9, "模型给的现行学名": 24, "模型给的阶元": 10, "模型弃权": 6, "模型的说明（原文）": 70,
                  "按模型的名字查 GBIF 得到": 34, "评分结果": 18, "备注": 40}
        for name, df, tags in (("未链接正确", fail, FAIL_TAGS), ("链接正确", ok, OK_TAGS)):
            ws = wb[name]
            ws.freeze_panes = "E2"
            for i, col in enumerate(df.columns, start=1):
                letter = get_column_letter(i)
                ws.column_dimensions[letter].width = widths.get(col, 14)
                head = ws.cell(row=1, column=i)
                head.font = Font(bold=True)
                head.alignment = Alignment(wrap_text=True, vertical="top")
                if col in tags or col == "备注":
                    head.fill = PatternFill("solid", fgColor="FFF2CC")
                    if col in tags:
                        dv = DataValidation(type="list", formula1='"是"', allow_blank=True)
                        ws.add_data_validation(dv)
                        dv.add(f"{letter}2:{letter}{len(df) + 1}")
                for row in range(2, len(df) + 2):
                    ws.cell(row=row, column=i).alignment = Alignment(wrap_text=True, vertical="top")
                if col == "扫描页":
                    for row in range(2, len(df) + 2):
                        c = ws.cell(row=row, column=i)
                        c.hyperlink, c.style = c.value, "Hyperlink"
    fail.to_csv(OUT / "link_trace_review_not_correct.csv", index=False)
    ok.to_csv(OUT / "link_trace_review_correct.csv", index=False)
    print(f"not correct: {len(fail)} rows; correct on expert text: {len(ok)} rows -> {OUT}")
    print(counts.to_string())


if __name__ == "__main__":
    main()
