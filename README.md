<a id="english"></a>

# Academic Response Skill v1.1.0

**Keep every reply accurate, concise, well organized and grounded in evidence. Invent nothing and address every question.**

Academic Response helps you work through a decision letter, plan revisions and draft a point-by-point reply. It can also check a reply you’ve written against your revised manuscript.

We indexed all the text we could extract from the peer review files available for **2,427 papers in 24 journals**, including *Nature*, *Nature Genetics* and *Nature Methods*. The index preserves the order of the correspondence, including minor comments, follow-up questions and requests we could not match to an author’s reply. [What the index covers](docs/validation.md#review-material)

One numbered comment can contain several requests. Academic Response checks each one against your reply, even when none of the [98 practical checks](academic-response/references/patterns.md#english) applies.

The material covers seven article types, including Brief Communications and Registered Reports. A model assigned 2,095 papers to 28 fields, including genetics, medicine, physics and climate science.

The download includes a [journal guide](academic-response/references/journals.md#english) covering 21 journals and a [searchable case library](academic-response/references/sources.md) with **64 issues from 16 papers in six journals**. The original review files and the full-text index remain local.

## What it can do

- **Read a decision letter.** Pick out each question, identify which claim or figure it concerns and distinguish an editorial requirement from a reviewer’s suggestion.
- **Plan revisions.** Decide what the existing results can answer, when another analysis would help and when to narrow a claim.
- **Revise figures.** Check what a disputed symbol means and whether it belongs on that panel. Preserve unresolved features. Make supported edits to a copy and compare the export, caption and text with the reply. [Figure revision guide](academic-response/references/figures.md#english)
- **Write a reply.** Give a direct answer to each subquestion before describing edits. Match each claim to the exact passage or figure. Keep the same measure, comparison, direction and uncertainty. Distinguish a reason offered in the reply from one actually added to the paper. [Check a reply](academic-response/references/reply.md#english)
- **See manuscript edits.** In Revised text, deletions appear in ~~strikethrough~~ and additions in **bold**. Keep common wording plain and mark the shortest meaningful change.
- **Check your draft.** Flag unanswered questions, conflicting numbers and revisions described as complete while still in progress. You can also request a seven-part assessment and a radar chart.
- **Handle a second round.** Compare the new comments with your previous reply and identify what the reviewer still wants to know.

## Try a figure revision

> The reviewer cannot see the intervals in Fig. 2b or tell the two lines apart in grayscale. Here are the plot, code and caption. Revise copies, check the output at the intended width and draft a reply. Tell me what you could verify.

The skill checks whether the symbols obscure the intervals, whether the chart includes them and what they mean. If the estimates are available, it can revise the plotting code and check a fresh export. With a screenshot alone, it can identify visible problems and propose edits. It cannot reconstruct observations from the image.

For a multipanel PDF, specify which panels the reviewer means. The skill can check their labels separately, flag text cut by a panel boundary and distinguish a full legend entry from a word inside another entry. It also flags large overlaps between extractable text boxes. Test the actual reading task on the placed page. A plot embedded as a bitmap still needs visual inspection.

> Both names appear in the legend, but the reviewer thinks the curves are reversed. Trace each series from the data column to its line and symbol. Check the wording next to each symbol separately. Keep the data unchanged and flag any mapping you cannot confirm.

If two labels trade places, a search across the whole panel can still find both. For a PDF with selectable labels, use [one region per legend entry](academic-response/references/figures.md#english). Check the arrangement again after export. The text check alone cannot tell which series a symbol represents.

> Only Fig. 4b should change from centimetres to millimetres. Here are the verified results, partially edited code and old caption. Check every point and interval, leave Fig. 4a alone, and distinguish changes to the code from changes you can see in the exported figure.

The skill includes a [plot input check](academic-response/references/figure-data.md#english). It compares the supplied results with the numbers used for plotting. With repeated SVG labels, identify the target group or text element in the source. Inspect the final figure for clipping and legibility.

## An Alzheimer’s disease study in *Nature*

If a blood test is positive, how likely is it that the person has Alzheimer’s pathology? Does the answer change with age? [Aarsland and colleagues](https://www.nature.com/articles/s41586-025-09841-y) used a blood marker, plasma pTau217, to estimate how common Alzheimer’s disease (AD) pathology was in Norway’s HUNT study.

**[Anonymous Referee 2, first round, p. 2](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=2)** raised two related questions.

- **Comment 2 (paraphrased).** The cutoffs came from studies with a higher proportion of people with cognitive impairment. How might applying them in a community sample affect the prevalence estimate? HUNT had no independent check against PET scans or cerebrospinal fluid biomarkers.
- **Comment 5 (excerpt).** “It is critical to show the positive predictive value and negative predictive value by age strata.”

**How the authors replied.** In [point 2, pp. 8–9](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=8), they warned that “circularity is possible” because they estimated prevalence using the marker they were evaluating. In [point 5, pp. 9–10](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=9), they reported estimates for participants aged 70 and older, then repeated the analysis assuming the test performed less well. Their letter calls the new table Supplementary Table 8. It appears in the published paper as [Extended Data Table 8](https://www.nature.com/articles/s41586-025-09841-y/tables/8).

**A draft using Academic Response.** We wrote this example from the public record. The analysis and results are the authors’ own.

> **2.** We did not validate the cutoffs against PET or cerebrospinal fluid biomarkers in HUNT. We therefore cannot establish whether they overestimate or underestimate prevalence in this community. We have clarified this limitation in the discussion. Our exploratory analysis uses each age group’s weighted pTau217 positivity rate as a proxy for prevalence and assumes that sensitivity and specificity from other cohorts apply here. This creates a risk of circular reasoning.
>
> **5.** We report estimates for five age groups in Extended Data Table 8. From ages 70–74 to 90 and older, the median positive predictive value rose from **59.9% to 92.6%**, while the median negative predictive value fell from **97.9% to 84.9%**. When we moved sensitivity and specificity 10% of the way toward 0.5, the age pattern persisted. For the full group aged 70 or older, the median positive predictive value fell from 77.4% to 71.9% and the median negative predictive value from 95.4% to 92.9%.

**Why separate the answers?** One [check drawn from reviews across journals](academic-response/references/generalization.md#english) is to ask which results were verified in the new population. Here, 92.6% is an estimate that depends on the assumed prevalence in the oldest group. Without the answer to comment 2, readers might take this figure as evidence that the test itself becomes more sensitive with age.

Adapted from Aarsland et al. and Anonymous Referee 2 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Download and use the skill

The [skill folder](academic-response/SKILL.md) and the ZIP include the figure tools. Review the exported copy alongside the reply before submission. See [evaluation and limits](docs/validation.md#what-we-checked-for-v110).

**1. Download the skill.** [Download v1.1.0 (ZIP)](https://github.com/peiyanggao/academic-response-skill/releases/download/v1.1.0/academic-response-v1.1.0.zip), unzip it and import the `academic-response/` folder into an agent that supports `SKILL.md`. To get the full source code, run this command.

```sh
git clone --depth 1 --branch v1.1.0 https://github.com/peiyanggao/academic-response-skill.git
```

**2. Ask your agent or AI assistant.** Copy this message.

```text
Please download and install the academic-response skill v1.1.0 from
https://github.com/peiyanggao/academic-response-skill/tree/v1.1.0/academic-response
If you can read it but cannot install it, use it in this chat.
```

If your assistant cannot open links, paste the [short prompt](academic-response/references/chat.md#english) and a de-identified review comment.

<a id="中文"></a>

# 回复学术审稿意见 v1.1.0

**准确、精炼、有条理、有依据、不编造不漏答。**

收到审稿意见后，哪些地方需要改，哪些问题用现有结果就能解释？这个技能可以帮你逐条判断、安排修稿、起草回信。已经写好回复的，也可以拿它和修订稿逐项核对。

我们整理了 *Nature*、*Nature Genetics*、*Nature Methods* 等 **24 本期刊、2,427 篇论文**的同行评审材料，把现有文件中能提取的全部文字按原文顺序编入索引。次要意见、后续轮次的追问，以及找不到对应作者回复的意见，都保留在内。[材料范围与统计方法](docs/validation.md#review-material)

一条审稿意见里可能有好几个问题。技能会把它们拆开，逐一核对你的回信。即使在 [98 条核查要点](academic-response/references/patterns.md#中文)里找不到对应项，也会把这条要求列入清单。

这些材料涵盖简报、注册报告等七种稿型。其中 2,095 篇论文由模型标注学科，涉及遗传学、医学、物理学、气候科学等 28 个领域。

下载包中的[期刊指南](academic-response/references/journals.md#中文)收录了 21 本期刊的例子，[案例库](academic-response/references/sources.md)可查 **6 本期刊、16 篇论文的 64 个问题**。原始审稿文件和全文索引不随包分发。

## 它能帮你做什么

- **读懂审稿意见。** 拆出每个问题，找到审稿人质疑的结论或图表，分清编辑的明确要求和审稿人的建议。
- **判断要不要补分析。** 看现有结果能回答什么，补做哪项分析才有用，哪些结论需要收窄。
- **按意见改图。** 核实有争议的符号表示什么、是否应在这幅分图出现。保留待核要素，在副本上完成有依据的修改，再用导出图、图注和正文核对回信。[改图指南](academic-response/references/figures.md#中文)
- **逐条起草回信。** 先直接回答每个子问，再说明改动。把每项主张对回具体原句或图面，保留指标、对照、方向和不确定性。分清回信补充的理由和真正写入文稿的解释。[回信核对指南](academic-response/references/reply.md#中文)
- **查看论文改动。** 在 Revised text 中，~~删去的文字~~用删除线标出，**新增的文字**加粗。只标出有完整含义的改动，未改文字保持原样。
- **核对回信和修订稿。** 找出漏答的问题、前后矛盾的数字，以及还在做却写成已完成的修改。也可以按需做七个维度的评阅，生成雷达图。
- **回应复审意见。** 对照上一轮的回信，看看审稿人这次还想弄清什么。

## 试一次改图

> 审稿人说图 2b 的区间看不清，灰度下也分不清两条线。这是图、绘图代码和图注。请在副本上修改，按实际排版宽度检查，起草英文回复，并告诉我哪些地方核实过。

技能会检查区间是否被点遮住、是否实际画出、代表什么。若有可核实的估计值，可以改绘图代码，再看新导出的图。只有截图时，也能指出可见问题并给出改法，不能从截图还原原始观测值。

多幅分图排在同一页 PDF 时，可以指定审稿人提到的分图，逐格核对标签。工具会提示跨界文字，并区分独立的图例条目和其他条目中的同名片段。还可提示可提取文字框的大面积重叠。回到排版页重做读图任务，嵌入的位图仍需打开查看。

> 图例两个组名都在，但审稿人怀疑曲线标反了。请从数据列追到每条线和每个符号，逐项核对符号旁的文字。保留数据，把无法确认的对应关系单列。

两项图例文字对调后，搜整幅分图仍能找到两个组名。PDF 文字可提取时，可以[给每个图例条目单独选区](academic-response/references/figures.md#中文)，重新导出后再看位置。只核文字无法确定符号代表哪组。

> 只有图 4b 要从厘米改成毫米。这是核实过的结果、改到一半的绘图代码和旧图注。请逐点核对数值和区间，保留图 4a。把代码已改的地方与导出图中确认的改动分开写。

技能提供[绘图输入核对](academic-response/references/figure-data.md#中文)，可以比对提供的结果与实际绘图数值。遇到同名 SVG 标签，先在源码中定位目标组或文字对象。最终仍需查看成图有无裁切、能否读清。

## 《Nature》阿尔茨海默病研究的审稿实例

血检呈阳性的人，有多大可能存在阿尔茨海默病（AD）相关的病理改变？这个概率会随年龄变化吗？[Aarsland 等人](https://www.nature.com/articles/s41586-025-09841-y)在挪威 HUNT 研究中，用血浆 pTau217 估算社区人群中这类病理改变的患病率。

**[首轮审稿人 2，第 2 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=2)** 提出了两个相关的问题。

- **第 2 条，意译。** 这套阈值来自认知障碍者占比较高的研究。HUNT 队列没有用 PET 或脑脊液标志物做独立验证。把这套阈值用到社区人群中，会怎样影响患病率的估计？
- **第 5 条，原文节译。** “按年龄组分别报告阳性预测值和阴性预测值至关重要。”

**作者怎么回？** 作者在[第 2 条回复中（第 8–9 页）](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=8)指出，用同一标志物估算患病率、再评估它的预测能力，可能产生循环推断。他们在[第 5 条回复中（第 9–10 页）](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=9)列出 70 岁及以上人群的分龄估计，又假定检测的灵敏度和特异度有所下降，重新计算了预测值。回信里的“补充表 8”在发表稿中改称[扩展数据表 8](https://www.nature.com/articles/s41586-025-09841-y/tables/8)。

**用这个技能怎么回？** 以下是根据公开材料重新拟写的回信示例，分析和数据均来自原作者。

> **第 2 条。** 我们没有在 HUNT 队列中用 PET 或脑脊液标志物独立验证这些阈值，因此无法判断它们会高估还是低估当地人群的患病率。我们已在讨论中说明这一局限。探索性分析以各年龄组血浆 pTau217 的加权阳性率近似代表患病率，并假设其他队列报告的灵敏度和特异度也适用于 HUNT。由于患病率也来自这项检测，推算预测值时存在循环论证的风险。
>
> **第 5 条。** 我们在扩展数据表 8 中列出了五个年龄组的估计值。从 70–74 岁组到 90 岁及以上组，阳性预测值的中位数从 **59.9% 升至 92.6%**，阴性预测值的中位数从 **97.9% 降至 84.9%**。在更保守的分析中，我们将灵敏度和特异度各自与 0.5 的差距缩小了 10%。分龄趋势保持不变。合并所有 70 岁及以上参与者后，阳性预测值的中位数从 77.4% 降至 71.9%，阴性预测值的中位数从 95.4% 降至 92.9%。

**为什么分开回？** 多本期刊的审稿人都问过一个问题，换了研究人群，哪些结果还成立？这个技能会帮你区分[哪些是推算，哪些经过了独立验证](academic-response/references/generalization.md#中文)。这里的 92.6% 是根据高龄组的假定患病率推算出来的。漏掉第 2 条的解释，读者就可能误以为检测本身的灵敏度随年龄提高了。

案例根据 Aarsland 等人与匿名审稿人 2（Anonymous Referee 2）的公开材料翻译、改写，原材料采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。

## 下载与使用

[技能目录](academic-response/SKILL.md)和下载包均含改图工具。提交前，请逐项对照英文回信和实际导出件。可查看[评测范围和局限](docs/validation.md#what-we-checked-for-v110)。

**1. 直接下载。** [下载 v1.1.0 技能包（ZIP）](https://github.com/peiyanggao/academic-response-skill/releases/download/v1.1.0/academic-response-v1.1.0.zip)，解压后把整个 `academic-response/` 文件夹导入支持 `SKILL.md` 的智能体。需要完整源代码时，可运行下面的命令。

```sh
git clone --depth 1 --branch v1.1.0 https://github.com/peiyanggao/academic-response-skill.git
```

**2. 让智能体或 AI 助手帮你安装。** 直接把这段话发给它。

```text
请从下面的地址下载并安装 academic-response 技能 v1.1.0。
https://github.com/peiyanggao/academic-response-skill/tree/v1.1.0/academic-response
如果能读取但不能安装，请在这次对话中按它的指引帮我回复审稿意见。
```

如果 AI 打不开链接，把[精简提示词](academic-response/references/chat.md#中文)和脱敏后的审稿意见一起贴给它即可。

<!-- star-history -->

## Star history · 星标趋势

![Cumulative GitHub stars by date added · 按标星日期累计的 GitHub Star 数量](docs/stars.svg)

Updated daily. Only current stars are counted. 每日更新，仅统计仍保留的 Star。 [Live count · 查看实时数量](https://github.com/peiyanggao/academic-response-skill/stargazers)
