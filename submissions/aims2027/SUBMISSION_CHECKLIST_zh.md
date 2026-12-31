# AIMS 2027：最终投稿清单

2026-12-24 的状态，分支 `study/proxy-validity-audit`。投稿由作者本人完成；目前没有提交任何东西。
英文版：[SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md)。

## A. 已就绪

| 项目 | 位置 | 状态 |
| --- | --- | --- |
| 最终 PDF | `submissions/aims2027/paper/aims2027_paper.pdf` | 9 页；正文止于第 8 页（上限 8 页，参考文献不限）；COLM 模板，字体已嵌入，无溢出行 |
| 标题、关键词、TL;DR、摘要（249 词）和备选摘要 | `submissions/aims2027/OPENREVIEW_METADATA.md` | 摘要与 PDF 一致 |
| 贡献声明（草稿）、可复现性声明、AI 披露 | `submissions/aims2027/OPENREVIEW_METADATA.md` | 贡献声明等作者修改 |
| 论断与证据对应表 | `studies/proxy-validity-audit/CLAIM_EVIDENCE_MATRIX.csv` | 41 条论断；374 个印出来的数值从已提交文件重算或读取，全部一致；LaTeX 源文件里每个数字都有出处 |
| 重建 | `bash studies/proxy-validity-audit/reproduce.sh` | 离线运行，不调用模型；三项冻结校验通过 |
| 测试 | `pytest -q` | 222 通过，1 个预期失败 |
| 施工记录 | `studies/proxy-validity-audit/BUILD_RECORD.md`、`BUILD_RECORD_zh.md` | 第 1 到 13 节 |

## B. 没有阻止投稿的问题，但有三件事要由作者本人完成

1. 作者通读一遍最终 PDF，并愿意为每一条论断署名（矩阵的 `full_claim_review` 一列仍写着“作者尚未审阅”）。
2. 作者确认或更正 AI 披露（下面第 1 到 6 题）。论文现在的措辞只写了有记录的内容，无论选哪个答案都成立；答案可能让某一句写得更准确。
3. 作者决定两个参考字符串怎么处理（第 7 题）。无论怎么选，论文都是对的。

## C. 需要作者回答的问题（2026-12-31 已回答；答案见 `studies/proxy-validity-audit/BUILD_RECORD_zh.md` 第 14 节；未完成：第 9 题，以及第 13 题下可能的修改）

**AI 使用（答案写进施工记录；只有注明之处才改论文）**

1. 交付前与之讨论过测试页 8992643 和 8992644 的助手是：
   [ ] 被评测的模型家族之一（Claude 或 Gemini） [ ] 其他产品 [ ] 不记得
2. 独自标注时，正在标注的那一页上有没有开着任何 AI 工具？
   [ ] 没有 [ ] 有，只用来查资料 [ ] 有，它提出过标注建议 [ ] 不记得
3. 第二位标注者有没有告诉你她没有用 AI 助手？
   [ ] 说过 [ ] 没说过 [ ] 没问过
4. 你本人读过分析代码吗？
   [ ] 没有 [ ] 粗看过 [ ] 读过评分和分析脚本 [ ] 全部读过
5. Antigravity（2026-12-08 的提交：审核回放脚本和测试）：论文里现在还有哪部分用到它吗？
   [ ] 没有 [ ] 有：____ [ ] 不记得
6. 施工方案 V3 和 V3.1 最初由谁生成：
   [ ] ChatGPT [ ] Claude [ ] Antigravity [ ] 你本人 [ ] 混合
   （如果第 1 题选“其他产品”且第 2 题选“没有”，局限 7 可以照此写明；否则保持原样。）

**参考字符串（对照图在 `studies/proxy-validity-audit/results/gold_string_check/`）**

7. `Emberizinœ`（Butler 8992408）：[ ] 印的是 -æ，记入 `scan_text` [ ] 印的是 -œ，不动 [ ] 看不出来，不动
   `Turritellœ`（Reeve 8967281）：[ ] 印的是 -æ，记入 `scan_text` [ ] 印的是 -œ，不动 [ ] 看不出来，不动
   （记入 `scan_text` 属于冻结之后改金标：需要你逐行决定，记入 `gold/gold_changes_gloria.csv` 和 `DEVIATIONS.md`；冻结分析仍是主分析。）

**文字**

8. 摘要：[ ] 默认版（分类名结果在前） [ ] 备选版（错误接受和错误拒绝在前）
9. `OPENREVIEW_METADATA.md` 里的贡献声明：[ ] 照草稿 [ ] 我自己改
10. “指南 v0.3、v0.4 是在读过开发页上的模型输出之后写的”这条披露：2026-12-24 已确认。无需处理。
11. 动物命名法规第 27 条（名称中不用连字）：因为法规网站拒绝自动访问，原文只看到了搜索摘录。
    [ ] 我打开 code.iczn.org 看过，没错 [ ] 删掉这条引用
12. OpenReview 上的许可：[ ] CC BY 4.0 [ ] 其他：____
13. 我已读过最终 PDF 并接受其中的论断：[ ] 是 [ ] 需要改：____

## D. 只能由作者完成

- 回答 C 部分。
- 在 2027 年 1 月 4 日 23:59（太平洋时间）之前到 OpenReview 提交（PDF，以及 `OPENREVIEW_METADATA.md` 里的标题、关键词、TL;DR、摘要）。
- 提交之后说一声，届时为所提交的那个提交准备 `aims-2027-submission` 标签的命令。
