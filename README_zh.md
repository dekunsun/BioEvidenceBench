<div align="center">

# BioEvidenceBench

### AI 智能体从历史科学文献中抽取信息、给出出处、关联数据库时，证据在哪里丢失？

**Dekun Sun** · University of Pennsylvania · [ai4s.fyi](https://ai4s.fyi)

*开放研究试点 · 2026 年 11 月 · 公开技术报告，尚未经过同行评审*

[![Freeze verified & tests](https://github.com/dekunsun/BioEvidenceBench/actions/workflows/ci.yml/badge.svg)](https://github.com/dekunsun/BioEvidenceBench/actions/workflows/ci.yml)

[**English**](README.md) · [**决策备忘录**](docs/product.md#中文版) · [**技术报告**](https://dekunsun.github.io/BioEvidenceBench/docs/preprint/preprint.html) · [**RL 技术报告**](https://dekunsun.github.io/BioEvidenceBench/docs/rl_report/rl_report.html) · [**完整结果**](docs/results.md) · [**经验教训**](docs/lessons_learned.md) · [**如何复现**](#如何复现实验) · [**Poster**](poster/preview.png)

</div>

> **代理指标效度审计（Proxy Validity Audit）。** 一项后续研究：OCR 质量指标、模型之间的一致性和训练奖励，
> 与下游科学数据质量之间是什么关系。位于分支 `study/proxy-validity-audit`：
> [分析代码](https://github.com/dekunsun/BioEvidenceBench/tree/study/proxy-validity-audit/studies/proxy-validity-audit/scripts) · [结果表](https://github.com/dekunsun/BioEvidenceBench/tree/study/proxy-validity-audit/studies/proxy-validity-audit/tables) · [复现说明](https://github.com/dekunsun/BioEvidenceBench/blob/study/proxy-validity-audit/studies/proxy-validity-audit/README.md#reproduce) ·
> [研究记录](https://github.com/dekunsun/BioEvidenceBench/blob/study/proxy-validity-audit/studies/proxy-validity-audit/STUDY_RECORD_zh.md) · [论断与证据对应表](https://github.com/dekunsun/BioEvidenceBench/blob/study/proxy-validity-audit/studies/proxy-validity-audit/CLAIM_EVIDENCE_MATRIX.csv)

## 一个被读错的学名，会变成错误的科学记录

在 1849 年出版的贝类著作 *Conchologia iconica* 中，书页上印着一个物种学名：**`BULIMUS CHILENSIS`**。数字化时，图书馆早期的 OCR（光学字符识别）系统却把它读成了 **`BuLlMLS CiilLE.NSls`**。

表面上看，数字化已经完成：书已上网，页面也能搜索。把这段文字交给大语言模型，它甚至能准确找出这个学名所在的行。可只要模型忠实复制了上游的错字，最后存进数据库的依然是一个错误名称。

<p align="center"><img src="docs/assets/overview/fig01_scan_name_zh.png" width="820" alt="1849 年扫描页上的印刷学名 BULIMUS CHILENSIS、图书馆旧 OCR 读成的 BuLlMLS CiilLE.NSls，以及数据记录需要的准确学名"></p>

<sub>真实页面（BHL 第 8966790 页）。OCR 文字从图书馆的文件原样复制；现代 OCR 和专家转录都把学名读对了。扫描图来自 Biodiversity Heritage Library，经 IMPACT 专家转录集，CC BY 3.0。</sub>

同样的隐患藏在生物多样性遗产图书馆（BHL）约 6,400 万页历史文献里。这些历史自然科学著作记录了大量物种名称、采集地点、研究者和观察日期。OCR 和大语言模型能帮我们把书页转成结构化数据，汇入 GBIF 等现代数据库。但把文字从纸面搬到屏幕，不等于产出了一条可信的科学记录——上游的一处小错，往往会在下游不断放大。OCR 读错一个字母，不仅会让学名失真，还会直接导致后续的检索和数据库关联失效；即便上游文字提取完全无误，历史名称也可能因分类学变迁而对不上今天的名录；而一条看似合理的结果，如果缺少可核查的证据，研究者依然无从验证。

**BioEvidenceBench 测量的是：从扫描书页到数据库记录，可信的数据究竟在哪一步丢失。** [FineBooks](https://huggingface.co/blog/finebooks/historical-books-ocr-leaderboard) 等项目问的是 AI 能否准确转录历史书籍；这里问的是，书页上的学名、地点和日期能否变成别人可以核查的数据，以及一个便宜的小模型能否被训练来直接修复文字。

## 从书页到可用记录，需要经过哪些环节？

一张书页变成科学数据，通常不只是调用一次模型。信息会经过多个环节，每一步都可能出错。

<p align="center"><img src="docs/assets/overview/fig04_pipeline.png" width="820" alt="历史书页经过六个环节形成可核查的科学记录"></p>

| 环节 | 简单解释 | 可能发生的错误 |
| --- | --- | --- |
| **1. 识别文字** | OCR 将扫描图片转为文字。 | 学名中一个字母被读错。 |
| **2. 提取信息** | AI 找出物种、人物、地点、机构和事件日期。 | 漏掉实体，或多提取了无关内容。 |
| **3. 保存证据** | 给每个值附上原文行号和逐字引语。 | 输出看起来合理，却无法在文字中找到。 |
| **4. 关联实体** | 将历史学名关联到今天的分类学记录。 | 物种改过名称，或数据库查到了错误分类单元。 |
| **5. 定义范围** | 用书面规则规定什么算一条记录。 | 把索引词条或文献引用当作观察记录。 |
| **6. 人工复核** | 研究者或馆员检查不确定、有风险的结果。 | 把两个模型意见一致误当成正确。 |

**一条真实记录走过这些环节。** Butler 1907 年书中 Sykes' Wagtail 的条目：旧 OCR 读坏了日期，抽取和证据都没问题，直接查数据库只查到属，最后由人工审核定下这条记录。

<p align="center"><img src="docs/assets/overview/fig00_pipeline_trace_zh.png" width="820" alt="Butler 1907 年一条记录走完 OCR、抽取、证据、关联、审核五个环节：旧 OCR 读坏了日期，直接查 GBIF 只匹配到属，人工审核后得到完整记录"></p>

**BioEvidenceBench 评估这些环节的可靠性。** 其中数据范围定义和人工复核会贯穿多个处理阶段，因此六个维度并不一定是依次执行的六道工序。它是一项研究评测和工作流程分析，**不是**已经上线的数字化或馆员审核产品。

**为什么这对科学领域的 AI 智能体也重要。** 无论是固定流程还是 AI 智能体来做，都要经过这些环节。一个从文献里挖掘科学事实的智能体，同样要读懂书页、找出事实、说明每条出自哪里、把名称对应到今天的数据库，并把不确定的结果交给人。每一步都可能悄悄出错，每一步也都可以像这个试点一样检验；下面的发现说明哪些检查最要紧。BioEvidenceBench 评估的是科学智能体可以使用的证据处理能力，并不宣称自己已经是一个完整的科学智能体。

## 实验怎么做：同一页书，用三种文字版本测试

研究选取[生物多样性遗产图书馆（BHL）](https://www.biodiversitylibrary.org/)中的两部英文著作：

- **Lovell Reeve, *Conchologia iconica*, vol. 5（1849）**：历史贝类描述。
- **Arthur G. Butler, *Birds of Great Britain and Ireland*, vol. 2（1907）**：历史鸟类学名和描述。

<p align="center"><img src="docs/assets/overview/fig11_books_zh.png" width="820" alt="Reeve《Conchologia iconica》（1849）的文字页、同一卷的 Bulimus 图版 XVII，以及 Butler《Birds of Great Britain and Ireland》（1907）的一页"></p>

<sub>两本书的真实书页（BHL 第 8967281、8992647 页，经 IMPACT 专家转录集，CC BY 3.0），以及 Reeve 同一卷的图版 XVII（Internet Archive，公有领域）。</sub>

为了控制变量，同一张书页分别用三种文字输入模型：

| 文字版本 | 含义 |
| --- | --- |
| **旧 OCR** | 数字图书馆早期提供的识别文本。 |
| **现代 OCR** | FineBooks 公开的开源模型 **dots.mocr** 输出。 |
| **专家转录** | IMPACT/BHL 提供的专家校正文稿，作为参考。 |

研究者在看模型答案之前，为 **22 页**人工标注了 **607 处信息**；其中 **6 页用于开发**，另外 **16 页锁定为正式测试集**，含 **421 处标注**。标注类别包括分类学名称、人名、地点、机构、事件日期；俗名另行计分。第二位标注者独立标注了 5 页，主要字段的**严格边界一致率为 0.90**，**有重叠即可的一致率为 0.95**。

预注册的核心研究问题是：**OCR 改善到什么程度后不再是主要瓶颈，证据核对与实体关联又在什么时候成为主要限制？** 实验在打开正式测试输出之前，冻结了标注、提示词、评分代码和分析计划。参见 [PREREGISTRATION.md](PREREGISTRATION.md) 与 [FREEZE.json](FREEZE.json)。

### 怎样判断模型的答案正确？

提取模型需要返回**原文行号和逐字引语**。程序会检查引语是否真的出现在输入文本中，再从原文截取字段值。因此，提取阶段不会悄悄把名称改写成另一个词。不过，这**不能证明 OCR 与原始扫描页完全一致**。

研究用三个层次来评分：

- **宽松匹配（Lenient）：** 是否找到了大致正确的文本位置？
- **严格匹配（Exact）：** 是否选中了完全一致的字符范围？
- **值级匹配（Value）：** 除有限的格式规范化外，是否保留了正确文字？

主要指标是 **Value F1**，综合准确率（Precision）和召回率（Recall）。它**不是 OCR 字符准确率，也不是正确页面所占比例**。95% 置信区间通过每本书分别进行 **1,000 次页面级 Bootstrap 抽样**计算。

*第一部分：提取管线评测（发现一至六）。第二部分是训练研究，在后面。*

## 发现一：改善 OCR 明显提高了下游信息提取质量

<p align="center"><img src="docs/assets/overview/fig02_ocr_results.png" width="820" alt="旧 OCR、现代 OCR 和专家转录下的 Value F1 对比"></p>

**预注册结果 · 16 页锁定测试集 · Claude Opus 5.5 · Value F1（越高越好）**

| 同一批页面，不同文字输入 | Butler：鸟类 | Reeve：贝类 |
| --- | ---: | ---: |
| 旧版 BHL OCR | **0.60** | **0.64** |
| 现代 OCR（dots.mocr） | **0.95** | **0.98** |
| 专家转录 | **0.98** | **0.98** |

<sub>表中为四舍五入后的数据，准确数值与 95% 区间见 [Results](docs/results.md)；插图为便于阅读未绘出区间，可打开[原始分析图](docs/figures/hero.png)查看区间。</sub>

在旧 OCR 条件下，模型经常**找对了位置，却复制了错误的字母**。如果只判断是否找到相应片段，宽松 F1 为 **0.93–0.97**；但要求文字值正确时，Value F1 只有 **0.60–0.64**。找到名字的位置与获得正确的名字，是两件不同的事。

对于这些页面，改善文字输入的收益远大于后续探索中单纯更换提取模型的收益。使用现代 OCR 后，抽取成绩已与专家转录相差约 **0.03 F1**。

**启示：** 在购买更昂贵的提取模型前，先检查重要信息是否已经在 OCR 阶段丢失。

## 发现二：整页字符错误很少，也可能读错关键学名

OCR 常使用 **CER（字符错误率）**衡量总体文字转录效果。但稀有的拉丁学名，即使只错一个字母，也可能影响科学检索和数据库匹配。

<p align="center"><img src="docs/assets/overview/fig05_name_preservation.png" width="820" alt="低字符错误率与学名未完整保留可以同时发生"></p>

**探索性结果：** 在同一批页面的 **24 种 OCR 版本**中（FineBooks 的 22 个模型、Mistral OCR 和图书馆的旧 OCR），学名保留率与下游 Value F1 的相关性明显高于整页 CER。学名保留率与 F1 的 Spearman 相关系数分别为 **0.95（Butler）**和 **1.00（Reeve）**；整页 CER 对应为 **−0.11** 和 **−0.61**。有几种 OCR 模型的整页 CER **低于 0.5%**，但只完整保留了 **57%–79% 的 Butler 学名**。

<p align="center"><img src="docs/assets/overview/fig07_fluent_error_zh.png" width="820" alt="Reeve 第 8967281 页：印刷学名 Turritella brevialis，图书馆旧 OCR 和 dots.mocr 读对了，DeepSeek-OCR-2 写成了 Turritella brevisis"></p>

<sub>真实例子（Reeve 第 8967281 页）：一个现代 OCR 模型写出了一个看似合理、但页面上并没有的学名。两个字母的错误几乎不影响整页字符错误率，只有逐个检查学名才能发现。</sub>

如果一套数字化系统的目标是支持生物多样性研究，验收 OCR 时就不能只看总字符错误率，还需要直接检查**科学名称有没有逐字保留**。

这是在有限书籍上的探索性观察，不能直接推广到所有历史文献或 OCR 模型。

## 发现三：名字提取得正确，现代数据库仍可能关联错误

书中印着一个正确的历史学名，AI 也将它提取正确，并不保证数据库查询一定找到正确物种。分类学名称会随着时间改变；同名、异名及分类观点差异，都可能影响关联。

<p align="center"><img src="docs/assets/overview/fig03_linking.png" width="820" alt="34 处历史鸟类名称中，简单数据库查询成功关联 20 处"></p>

**预注册结果：** 在专家转录中，有 **34 处符合条件的鸟类学名提及**在关联前已经正确。简单的 [GBIF](https://www.gbif.org/) 名称查询（不提供上下文，只是先按同页前文把缩写属名补全，如 `M. minuta`），成功将 **20 处**关联到正确分类单元，**14 处**失败，Recall 为 **0.59**。其中 **8 处只匹配到属、3 处匹配错误、3 处找不到记录**。

<p align="center"><img src="docs/assets/overview/fig08_linking_names_zh.png" width="820" alt="Butler（1907）中三个印刷学名都读对了，直接查 GBIF 却只匹配到属，右侧是今天的有效学名"></p>

<sub>14 处失败中的 3 处，按 1907 年的印刷原样。学名都读对了，直接查询却只匹配到属，因为这些物种后来改了名、移到了别的属，或并入了另一个种。</sub>

之后开展的**探索性实验**让 LLM 先依据原文上下文解释历史名称，再用候选现代名称查询数据库，同批材料上的关联 Recall 提升到 **0.91**。但这**不是一次新的独立盲测**，剩余的分类学争议仍需领域专家处理。

**启示：** 文本提取与科学实体关联应当分别建立指标、验证方法和改进计划。

## 发现四：相似的准确率，不代表相同的证据可靠性

对于较差的 OCR，可以用现代模型重读、让 LLM 修复旧文本，或者让多模态模型直接读取扫描图。探索性实验表明，这些方法有时能达到相近的值级准确率，却留下不同的审核证据。

| 路线 | Value F1（Butler / Reeve） | 审核时能看到什么？ |
| --- | --- | --- |
| **现代 OCR + 引语核对** | **0.95 / 0.98** | 输入 OCR 的逐字引语和行号；最终仍可以回到扫描页。 |
| **LLM 修复旧 OCR** | **0.96 / 0.91** | 被修复的文字有标记，但仍需与扫描页核对。 |
| **直接读取扫描图像** | **0.96 / 0.98**（值集合评分） | 可能读对名称，但模型提供的定位框未必可靠。 |

在修复实验中，约 **92% 的被修改值**正确，其余说明“语言流畅的修复”仍可能出错。另一个探索性测试中，视觉模型画出的方框真正覆盖正确词语的比例只有 **67%（Butler）/ 40%（Reeve）**；若要求方框与印刷的值充分重合（IoU ≥ 0.5），只有 **52% / 23%**。

**图像上的位置该从哪里来？** 后来的一个探索性测试回答了这个问题：作者在空白扫描图上，给全部 350 个测试提及手工画框作为标准（各路线运行前先冻结了计划）。抽取结果固定不变（Opus，引文校验，现代 OCR 文本），只换坐标来源：

| 坐标来源 | 给出方框的比例 | 给出的框里正确的（IoU ≥ 0.5） | 自信但错误的框 |
| --- | --- | --- | --- |
| **BHL 现有旧 OCR 的词框**，按引文对到现代文本上 | 88% | **96%** | 2% |
| OCRia-nano-1 行框，同样按引文对齐 | 94% | 71% | 3% |
| OCRia-1 自身的词位置（来自注意力） | 100% | 27% | 12% |
| 视觉模型自己画的框（直接看图另行抽取） | 100% | 40% | 37% |

方框应该借自 OCR 层，而不是让模型自己画。BHL 的 6400 万页已经带有这样的层，现代 OCR 文本可以直接继承；代价是旧 OCR 读坏的名字更常拿不到框（会如实标为缺失）。把作者的框收紧到墨迹范围后，排序不变。

预注册实验还发现，要求模型附上原文引语**没有提高已测得的抽取准确率**。这不是说证据无用：因为两种条件都已经由程序从源文本提取字段值，实验无法测量证据对审核时间和可追溯性的全部价值。

## 发现五：两个模型也可能同意同一个错误

减少人工审核的一种设想是：当**两个不同模型在相同或重叠位置提取出同一类别的信息**，而且证据和字段类型检查都通过时，就将该记录列为“拟自动接受”。BioEvidenceBench 在**预注册实验中以影子模式（Shadow Evaluation）测试**了这种规则：只计算哪些记录*本来会*被接受，没有真正跳过人工审核。

两个模型对 **99%–100% 的预测达成一致**，每本书、每种文字版本下最多只有 2 条预测未被一致性规则覆盖，数量不足以可靠判断“模型分歧”是否适合用于审核优先级。但更重要的是，拟自动接受的候选集合中仍存在错误：

| 输入文字 | 拟自动接受集合中的错误数：Butler | Reeve |
| --- | ---: | ---: |
| 专家转录 | **3** | **4** |
| 现代 OCR | **6** | **5** |
| 旧版 OCR | **50** | **75** |

<sub>预注册 RQ4 结果。这里统计的是拟自动接受集合中的**错误条数**，不是错误率，也不是模型一致率。详见[完整结果](docs/results.md)。</sub>

两个模型经常继承**同一处 OCR 误读**，因此达成一致并不能独立证明学名正确，更不能作为无需审核、直接发布科学记录的理由。任何自动放行或审核优先级规则，都需要用人工验证的数据单独检验。

## 发现六：“正确答案”的定义本身会改变评测结果

一个日期应该视为事件日期还是引用年份？地点短语是否包括介词？索引页中的名称算不算需要提取的提及？这些判断都会改变最终分数。

项目实际遇到了此类问题。专家转录本身偶尔也有拼写错误，因此研究单独记录扫描页中的真实写法，而不是默默修改参考文本。在针对 **1898 年 California Academy of Sciences 植物学文献 8 页**的探索性测试中，五项边界约定的裁定，使两种方法报告的 F1 从 **0.83 改为 0.94**。由于这些裁定发生在查看模型输出之后，报告同时保留裁定前后结果，**不把新分数当成独立测试中的模型改进**。

一次独立的**探索性整书实验**处理了 **682 页**有文本的页面。许多待复核记录来自索引页。明确将 BHL `Index` 页排除在当前任务范围之外后，拟议审核队列从 **1,404 处缩小到 555 处**。这是范围定义的改变，而不是模型准确性本身提高了。

**启示：** 数据范围、标注规则和审核策略，也是科学评测的一部分。

## 第二部分 · 训练研究：小模型能从示范里学会一部分修复，但光靠奖励学不会

既然旧 OCR 是学名丢失的主要环节，能不能让一个小而便宜的模型先逐行把文字修好，再做提取？后续研究训练了一个 0.6B 参数的开源模型（Qwen3-0.6B），训练数据来自同一套专家转录中的五本书；测试按事先定好的方案只跑一次，用的都是模型从没见过的行。

<p align="center"><img src="docs/assets/overview/fig06_rl_repair.png" width="820" alt="未训练模型、监督训练、强化学习以及两者结合时修好的受损词比例"></p>

- **给它看专家转录**（监督微调，SFT）：受损词修复率从 **4%** 升到 **40%**，包括学名、旧式长 s（ſ）和 æ 这类连字；同时改坏的正确词比训练前更少。
- **只用自动评分训练**（强化学习，GRPO）：它学会了**把 OCR 原样交回**。照抄从不扣分，而它自己的改动大多是错的，所以"什么都不改"最稳。
- **先监督训练、再做强化学习**：没有多修一个词，只是对本来正确的词更谨慎一些。
- **换一本没见过的法语书**：监督训练的模型保留了约一半的提升（修好 21% 的受损词）。
- **自动评分本身有漏洞。** 自动构造的攻击找到 3 个，人工逐条阅读又找到 2 个，例如把行末被断开的单词续写完整，也能拿满分。把评分层面能修的漏洞修掉、用已保存的答案重新评分后，结论没有变化（[审计第 3 部分](rl/REWARD_AUDIT.md)；探索性）。

训练好的模型已[作为研究用检查点公开](https://github.com/dekunsun/BioEvidenceBench/releases/tag/rl-sft-ocr-repair-v1)，**不能**用于自动替换图书馆的原文：它仍会改坏约 2% 的正确词。把它放在提取之前，旧 OCR 上的提取 F1 只从 0.60 升到 0.67（Butler）、从 0.64 升到 0.72（Reeve），而现代 OCR 约 0.95；它还把几个原本正确的学名改成了别的名字（[详情](results/sft_repair_pipeline/REPORT.md)）。完整结果见 [RL 技术报告](https://dekunsun.github.io/BioEvidenceBench/docs/rl_report/rl_report.html)（[PDF](docs/rl_report/rl_report.pdf)）。

**启示：** 对需要谨慎修改的任务，教会模型的是正确答案的示范；一个从不惩罚"什么都不做"的奖励，教会模型的就是什么都不做。

这些发现对一个要决定下一笔钱或审核人力投在哪里的图书馆或博物馆意味着什么，写在[决策备忘录](docs/product.md#中文版)里。

## 外部案例 · 《本草綱目》*Bencao gangmu*（Compendium of Materia Medica，探索性，古汉语）

同样的方法换一种文字还管用吗？第一个试点用的是《本草綱目》（1578 年成书）文淵閣四庫全書本的六个半叶：一部药典，条目里有药名、植物、人名、地名和引用的书。参考文本是 Kanseki Repository 的转录，由作者逐行对照扫描核过；在任何模型抽取这些页之前，作者标注了 224 个提及（药物或生物、人名、地名、引用书名）。Claude Opus 5.5 用与英文书相同的证据规则，从四种文本版本里抽取。

| 交给抽取模型的文本 | 字符错误率 | 名字完整保留（忽略异体字） | Value F1 |
| --- | ---: | ---: | ---: |
| 核对过扫描的参考文本 | 0 | 100%（100%） | 0.98 |
| Claude Opus 5.5 直接读扫描 | 0.03 | 88%（98%） | 0.87 |
| Claude Haiku 5.5 直接读扫描 | 0.15 | 69%（87%） | 0.68 |
| PaddleOCR 3.7（开源） | 0.26 | 68%（81%） | 0.72 |

<sub>按六个半叶重抽样估计的 95% 区间：参考文本 0.98 [0.95, 0.99]，Opus OCR 0.87 [0.83, 0.91]，Haiku 0.68 [0.58, 0.79]，PaddleOCR 0.72 [0.60, 0.83]。六页之内分不出 Haiku 和 PaddleOCR 的高下（差值 −0.04 [−0.11, 0.03]）。</sub>

<p align="center"><img src="docs/assets/overview/fig10_bencao_glyph_zh.png" width="820" alt="《本草綱目》写本页，框出人名陶弘景：写本上「弘」少一笔；Claude Opus 写成通行字形；金标准同时保留写本字形和规范形"></p>

- **英文书的结论在这里重现：** 决定抽取质量的是名字能否完整保留，而不是整页字符错误率。Haiku 的字符错误比 PaddleOCR 少，但丢的名字一样多，得分也不比它高。两者丢名字的方式不同：Haiku 多是把字写成通行字形（丢的 68 个里有 30 个），PaddleOCR 多是读错字或打乱双行小注的阅读顺序（84 个里有 58 个）。
- **新出现的一种损失：** Claude 读扫描时，常把写本上的异体字或避讳字写成通行字形（陶𢎞景 写成 陶弘景）。算不算错，会让 Opus 的名字保留率在 88% 和 98% 之间变化。英文书里与之相当的连字问题（如 æ）只造成 0 到 2 个点的差别。做古汉语评测，必须先说清记录是要忠于版本，还是只要能检索，并且两个分数都报。
- **独立测试集，只评分一次（2026-12-10）：** 另按固定规则选了 8 个半叶。作者先对照扫描核对文字、标注了 183 个提及，之后才让任何模型看这些页；冻结的配置只跑了一次（$1.14）。值 F1：参考文本 0.94 [0.91, 0.98]，Opus OCR 0.88，PaddleOCR 0.72，Haiku OCR 0.67；名字完整保留率 100%、93%、73%、71%。五个预注册假设里两个成立：参考文本高于 0.90（H1）；按名字保留率给三种 OCR 文本排序，与按值 F1 排序一致（H2）。三个被否定：把异体字形折算后，Opus 的名字保留率只提高 2.2 个点，不是预测的 5 个点（H3）；Haiku 因阅读顺序丢的名字比 PaddleOCR 多（31 对 13），其中 18 个出在同一个半叶，它把那页的列序读反了（H4）；Haiku OCR 文本上有 4 条引语对不上原文，占 187 条的 2.1%，超过 1% 的上限（H5）。标注规范和提示词是从上面六个试点半叶写出来的，所以只有这 8 个半叶是独立结果。详见[测试报告](results/bencao_test/REPORT.md)、[测试计划](docs/notes/bencao_prereg.md)、[试点报告](results/bencao_pilot/REPORT.md)、[标注规范](docs/notes/bencao_guide.md)。

## 研究结论为什么可以核查？

这是一个小型试点，但项目尽量使每个判断和结果都可追溯：

| 科学性保障 | 实际做法 |
| --- | --- |
| **人工参考答案** | 607 处人工标注；[版本化标注指南](ANNOTATION_GUIDE.md)；第二标注者复核 5 页。 |
| **锁定测试集** | 16 页用于正式测试，分析计划和结果文件在解封前冻结。 |
| **可机器验证的冻结** | [FREEZE.json](FREEZE.json) 保存金标准、提示词、评分与分析文件的哈希；`src/freeze.py --verify` 验证。 |
| **预注册与探索严格区分** | [PREREGISTRATION.md](PREREGISTRATION.md) 保存预先设定的比较；后续改动列在 [DEVIATIONS.md](DEVIATIONS.md)。 |
| **可检查的运行记录** | 原始模型输出、提示词、成本、设置和结果在 [`results/`](results/)；详见 [Evaluation settings](docs/eval_settings.md)。 |
| **统计不确定性** | 每本书分别报告页面 Bootstrap 区间；样本不足的比较明确不下结论。 |

标注边界不清、专家文本错误、开发集过拟合、API 返回不符合 Schema 的结果等问题，都记在 [Lessons learned](docs/lessons_learned.md) 中。

## 研究边界

- **样本有限：** 预注册实验只有两部英文印刷著作中的 **16 页正式测试页面**。两本书的 OCR 质量本身不同，因此分别报告，置信区间也较宽。
- **不能代表所有文献：** 预注册实验只覆盖英文印刷书；除下面的古汉语试点外，其他语言、书写年代、表格、图版、混合版式和手稿都没有评测。
- **古汉语目前只有开发集：** 一部书一个版本的六个半叶，由没有专业训练的作者标注（18 个专家问题未定），规范和提示词也是从这几页写出来的。8 页测试集已冻结，尚未标注。
- **无法完全排除训练数据接触：** 书籍和转录文本公开；后续记忆探针未发现明确证据，但不能证明模型从未见过。
- **金标准也存在判断空间：** 主体由一人标注、五页接受独立复核；解封后的规则调整明确作为探索性结果。
- **证据可追溯不等于科学事实自动正确：** 核对 OCR 引语不能独立证明扫描页中的文字无误，也不能解决历史分类学争议。
- **训练研究范围很窄：** 只有一个小模型、一种奖励设计、两个训练种子，锁定测试测的是逐行修复；接进提取流程的测试是之后才设计的（探索性）。公开的模型是研究用检查点，不是已部署的工具。
- **尚未经同行评审、尚未部署：** 这是一项开放研究试点。产品设想不作为已完成的实验报告。

## 进行中与未来工作

哪些已完成、哪些还开着、哪些是有意不做的（更新于 2026-12-10）。

| 事项 | 状态 | 已有的 | 还缺什么，或为什么停下 |
|---|---|---|---|
| 《本草綱目》独立测试集，8 个半叶 | **已完成**（只评分一次，2026-12-10） | 作者标注 183 个提及；冻结的抽取程序在四种文本上各跑一次；H1、H2 成立，H3–H5 被否定（[测试报告](results/bencao_test/REPORT.md)） | 有 3 个提及等专家确认（评分时算可选） |
| 阅读 LLM 链接器给出的理由 | **第一轮已完成** | 作者已为链接器的 53 条答案编码：16 条计分的失败（8 个名字）和 31 条正确链接（`results/linking_variants/trace_review/SUMMARY.md`）；得到的是失败方式，不是频率 | 答对的理由是否成立（尚未判断）；第二位阅读者 |
| 训练研究的奖励 v1.4 | **重新评分已完成；不计划训练** | 修掉评分漏洞后用已保存的测试答案重新评分：结论不变（[审计第 3 部分](rl/REWARD_AUDIT.md)） | 决定了 GRPO 结果的那个漏洞（照抄是安全的保底）只能通过新的训练来检验 |
| 图像级定位 | **已完成** | 发现四；`results/level3_anchor/` | |
| 手写体：William Roxburgh 1794 年的报告（大英图书馆 IOR/H/375） | **已暂停**（2026-12-03） | 页面索引和划分；照片由作者拍摄，不公开 | 可靠的参考转录需要能辨认十八世纪英文手写体的人；没有这样的人，结果测的更多是转录者而不是模型 |
| Reeve（贝类）学名关联 | **搁置** | 名称表已建，未标注 | 作者决定推后；关联结果只针对 Butler 的鸟类 |
| 在新封存页面上的第二轮预注册 | **草稿，未排期** | `PREREGISTRATION_v2.md` | 新页面、标注和第二位标注者 |
| 一个智能体端到端完成五个环节 | **未做** | 各环节分别测量 | 海报上的工作流是设想，没有端到端的运行 |
| 证据充分性数据集（智能体能否判断自己的证据不够） | **想法，未开始** | | |

## 如何复现实验

仓库公开了数据读取、标注指南、冻结实验协议、评分代码以及模型运行记录。大规模源页面文字由脚本重新获取，而不是全部放进仓库；少量用于标注的样本文字包含在项目中。**无需调用付费模型 API，也能检查方法并复现部分数据准备过程。**

```bash
# 在仓库根目录执行（需要 Python 和网络连接）
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt   # 锁定的精确版本；requirements.txt 只写了最低版本

# 获取文字版本，计算 OCR 统计
python src/load_gt.py
python src/fetch_legacy_ocr.py
python src/fetch_modern_ocr.py
python src/compute_cer.py
python src/compute_cer.py --version modern_dots-mocr

# 运行单元测试，核对冻结文件
pytest -q
python src/freeze.py --verify
python src/bencao_freeze.py --verify
python src/level3_score.py verify
```

每次推送都会在 [GitHub Actions](.github/workflows/ci.yml) 里自动运行这些检查，页首的徽章显示最近一次的结果。

如需**重新调用 LLM**，请查看 [`src/run_extraction.py`](src/run_extraction.py) 和 [运行设置](docs/eval_settings.md)。API 密钥、费用、模型调用方式、输出格式和测试集封存流程均影响结果。对已经查看过的页面重新运行，**不能称作新的盲测**。

## 关于这个项目

<p align="center"><img src="docs/assets/overview/cover_illustration.png" width="820" alt="历史自然史书籍经过 OCR、信息提取、证据核对、学名关联和人工审核，成为结构化生物多样性记录的概念插画"></p>

<p align="center"><sub>工作流程概念插画，不是真实书页，也不是已部署的产品。</sub></p>

**我做了什么：** 定义任务、写标注规范；在看到任何模型输出之前亲手标注全部 607 个参考提及；写好预注册并在测试前冻结；做错误分析和成本记录；写决策备忘录；训练、测试并公开发布小模型。

## 研究资料与数据来源

| 资料 | 内容 |
| --- | --- |
| **[技术报告](https://dekunsun.github.io/BioEvidenceBench/docs/preprint/preprint.html)** · [PDF](docs/preprint/preprint.pdf) · [Markdown](docs/preprint.md) | 研究问题、方法、统计、局限和参考文献。 |
| **[完整结果](docs/results.md)** · [运行设置](docs/eval_settings.md) | 所有预注册与探索性结果、区间和来源。 |
| **[标注指南](ANNOTATION_GUIDE.md)** · [金标准](gold/) | 标注边界、修正记录与人工参考数据。 |
| **[预注册](PREREGISTRATION.md)** · [冻结文件](FREEZE.json) · [变更](DEVIATIONS.md) | 测试前决定了什么、测试后又做了什么。 |
| **[RL 技术报告](https://dekunsun.github.io/BioEvidenceBench/docs/rl_report/rl_report.html)** · [PDF](docs/rl_report/rl_report.pdf) · [Markdown](docs/rl_results.md) · [训练报告](rl/TRAINING_REPORT.md) · [公开的模型](https://github.com/dekunsun/BioEvidenceBench/releases/tag/rl-sft-ocr-repair-v1) | 教小模型修复 OCR：监督训练与强化学习、奖励审计和发布决定。 |
| **[《本草綱目》试点报告](results/bencao_pilot/REPORT.md)** · [标注规范](docs/notes/bencao_guide.md) · [测试计划](docs/notes/bencao_prereg.md) | 古汉语外部案例：OCR 水平、抽取、字形忠实度和已冻结的测试集。 |
| **[经验教训](docs/lessons_learned.md)** · [故事](docs/stories/) · [笔记](docs/notes/) | 标注、数据质量、API、评测指标和训练中遇到的问题。 |
| **[决策备忘录与产品设计](docs/product.md#中文版)** · [海报](poster/preview.png)（[A1 PDF](poster/poster.pdf)） | 这次试点要回答的决策、六条建议、给馆员的工作流程设想；一张海报看完整个试点。 |
| **[FineBooks 数据集](https://huggingface.co/datasets/finebooks/bhl-impact-gt)** · [OCR 输出](https://huggingface.co/buckets/finebooks/bhl-ocr-outputs) | 专家转录和现代 OCR 的上游来源。 |

**许可与署名。** 专家转录来自 FineBooks 提供的 IMPACT/Biodiversity Heritage Library 数据（**CC BY 3.0**）；BHL 元数据为 **CC0 1.0**；公开 dots.mocr 输出的来源清单标明 **MIT**。本项目代码为 [MIT](LICENSE)，原创人工标注为 [CC BY 4.0](gold/LICENSE.md)。《本草綱目》转录来自 Kanseki Repository（**CC BY-SA 4.0**），含该文本的文件沿用此许可；扫描为公有领域。图文介绍中的插画属于解释性示意图；数字来自本项目的实验记录。

---

**扫描使历史书籍可以被看到，OCR 使它们能够被搜索。要让书中的文字成为可信的科学数据，还需要核对每个名称的写法、含义与证据。**
