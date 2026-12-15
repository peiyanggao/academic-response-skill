# Peer review response library / 审稿回复核心知识库

[English](#english) · [中文](#中文)

## English

For a first revision, identify **which claim in the manuscript this comment could change**. Read it alongside the evidence most likely to affect the decision. Then choose whether to explain existing material, add an analysis, explain a constraint or revise the conclusion.

This first synthesis draws on 64 issues in 16 development papers. Start with [15 actual follow-ups](followups.md#english) to see how exchanges unfolded. For your own comments, use the [index by topic and paper](index.md#english) or [nine response scenarios](strategies.md#english). See [cases.json](cases.json) for the structured records.

### One real exchange across rounds

[D10.3 · Simulations](cases/D10.md#issue-3-en) A reviewer asked how sample size, heritability and other conditions influenced performance. The authors reported adding simulations. At re-review, the reviewer still wanted to know what would happen if sample size changed in the same target population. The authors then reported halving the sample size. That setting appears in the published paper.

An author asking “We added simulations. Is that enough?” might receive this advice.

> Please share the sentence explaining the performance difference between populations and the rows in the simulation settings table that describe sample size. If the paper simply describes which scenarios perform better, we can check whether the results cover those scenarios. If it attributes the difference to sample size, we need to see whether size can vary while population and other conditions stay fixed. If that is infeasible, keep the observed difference and present its cause as a hypothesis to test.

This example is advice for a new author. The initial request explicitly concerned multiple factors. **Holding the population fixed** was a conditional suggestion at that point. It became an explicit request only in re-review.

### Find similar issues

| Claim at stake | Issues | Papers | Read together |
|---|---:|---:|---|
| A · Measurement, labels and endpoints | 8 | 8 | [Definitions and cohort records](cases/D12.md#issue-1-en) · [Composite endpoints and competing risks](cases/D15.md#issue-4-en) |
| B · Controls and fair comparisons | 11 | 10 | [A feasible comparator](cases/D09.md#issue-3-en) · [A completed trial](cases/D07.md#issue-1-en) |
| C · Statistics and uncertainty | 13 | 10 | [Fit and discrimination](cases/D14.md#issue-3-en) · [Actual validation events](cases/D11.md#issue-1-en) |
| D · External validation and generalizability | 5 | 5 | [Geography by task](cases/D09.md#issue-1-en) · [Individual prediction and group separation](cases/D16.md#issue-1-en) |
| E · Confounding, selection and causal interpretation | 6 | 5 | [An omitted covariate](cases/D03.md#issue-1-en) · [Selection outside the weights](cases/D08.md#issue-1-en) |
| F · Scope and wording of claims | 7 | 6 | [Limited follow-up](cases/D03.md#issue-3-en) · [Extending a finding to a field](cases/D13.md#issue-4-en) |
| G · Verification, presentation and editorial requests | 14 | 10 | [Release versions and inputs](cases/D05.md#issue-3-en) · [How firm is the instruction?](cases/D11.md#issue-4-en) |

Each issue has one main topic. Four were selected per paper for variety in designs, responses and subsequent feedback. Paper counts use distinct DOIs within each topic. A paper can recur across topics. Selection favored issues likely to change the advice, so counts cannot estimate frequencies or strategy success rates.

### What led to another question?

In 15 records from nine papers, **the same reviewer explicitly pursued the same issue**. This retrospective grouping identifies what remained missing, with each item listed once for a pre-draft check.

| What was missing? | Where to look again | Records |
|---|---|---|
| An explicit variable, definition or input | List covariates by outcome. Trace diagnostic codes and the order of composite calculations. | [D03.1](cases/D03.md#issue-1-en) · [D12.1](cases/D12.md#issue-1-en) · [D14.2](cases/D14.md#issue-2-en) |
| A comparison that distinguishes competing explanations | Check which factor changed, the reference set, excluded people and remaining errors. | [D04.1](cases/D04.md#issue-1-en) · [D04.2](cases/D04.md#issue-2-en) · [D10.3](cases/D10.md#issue-3-en) · [D12.2](cases/D12.md#issue-2-en) · [D14.4](cases/D14.md#issue-4-en) |
| Limits reflected in a potentially misleading claim | Recheck the time frame, target population and causal verbs in the abstract and discussion. | [D03.3](cases/D03.md#issue-3-en) · [D13.4](cases/D13.md#issue-4-en) · [D15.1](cases/D15.md#issue-1-en) |
| Evidence readers can see or results they can reconstruct | Verify versions, inputs, grouped data points, default worksheets and captions. | [D05.3](cases/D05.md#issue-3-en) · [D16.1](cases/D16.md#issue-1-en) · [D16.2](cases/D16.md#issue-2-en) · [D16.3](cases/D16.md#issue-3-en) |

Of the other 49 issues, nine received direct assessments, 27 had only overall feedback, 11 had no matched follow-up and two raised related but distinct questions. In [D02.1](cases/D02.md#issue-1-en) the same reviewer changed comparators. In [D02.2](cases/D02.md#issue-2-en) a different reviewer asked the related question. Classification uses the most relevant feedback after the selected reply. Later replies and assessments are listed separately. Acceptance, general thanks and silence cannot confirm resolution of an individual point.

### Use the evidence

1. **Letter only.** Read the explicit comment, affected claim and possible gap. Choose one or two decisive items from “Check first,” favoring original sentences, model descriptions or matching results. Preserve differences between “require,” “suggest,” “for example” and “at least.”
2. **Material available.** Separate completed work from pending tasks. If the claim exceeds the evidence, say what can stand and propose a feasible way to add evidence or narrow the claim. Check a counterexample under the same topic for overreach.
3. **Drafting.** Verify completed actions, result direction and uncertainty, wording before and after the edit and current locations. Without a revised manuscript, attribute changes to the authors’ account. Mark future work as incomplete in this round.
4. **Re-review.** Address what remains in the current request. Treat a shift to another comparator as a separate question. Preserve specific editorial instructions verbatim with their round.

### Sample and verification limits

- D01–D16 comprise 16 public review records (645 pages) and 16 published papers (402 pages) from six journals. Eight test papers were excluded from this synthesis. Historical letters from development cases were kept out of the skill.
- Each entry covers one issue. One action may address several issues. Keep the file’s round order and any notes about gaps, redaction or transcription. Version 0 may refer to presubmission correspondence, as in [D01](cases/D01.md#english). [D14](cases/D14.md#english) mentions earlier unpublished reviews, so its full first round cannot be reconstructed.
- Both language versions summarize or paraphrase. Short English fragments locate source passages. Each PDF starts at page 1. The full submission history, all separate supplements and execution environments were unavailable. Published wording cannot date an edit or establish that it led to acceptance.
- All 64 issues link to the published paper. Only partial checks were possible for the stain-specific result in [D02.3](cases/D02.md#issue-3-en), internal figure labels in [D06.4](cases/D06.md#issue-4-en) and figure moves in [D11.4](cases/D11.md#issue-4-en). The other checks also cover only cited passages. No whole-manuscript verification or code rerun is implied.
- See [data and maintenance](maintenance.md#english) for page checks. These cases inform development hypotheses. Use holdouts to test usefulness on unfamiliar manuscripts.

## 中文

第一次修回时，先找到**这条意见会改变论文里的哪一句判断**。把那句话和最可能改变处理方式的一处证据放在一起看。然后决定是解释现有材料、补分析、说明做不到的原因，还是改写结论。

本库用 16 篇开发论文中的 64 条争议做第一轮归纳。想看实际过程，可从 [15 条真实追问](followups.md#中文) 开始。要处理自己的意见，可查 [按主题和论文排列的索引](index.md#中文) 或 [九种处理情境](strategies.md#中文)。完整的结构化记录在 [cases.json](cases.json)。

### 先看一条真实的多轮意见

[D10.3 · 模拟研究](cases/D10.md#issue-3)　审稿人希望知道样本量、遗传力等条件如何影响方法表现。作者报告已加入模拟。复审时，审稿人仍想知道，在同一目标人群中改变样本量会怎样。作者随后报告了样本量减半的结果。发表版可以定位到这一设置。

如果作者当时问“已经补了模拟，够了吗”，可以这样回答。

> 请先贴出文中解释两个人群表现差异的那一句，以及模拟设置表里跟样本量有关的几行。如果文章只在描述哪些场景表现更好，我们可以先看现有结果有没有覆盖这些场景。如果文章还把差异归因于样本量，就要看能否固定人群和其他条件，单独改变样本量。做不到时，可以保留观察到的差异，把原因写成有待验证的解释。

这段话是根据案例写给新作者的示例。首轮的明确意见是研究多种条件的影响。**固定同一人群**在此时只能作为有条件的建议，到了复审才成为明确追问。

### 查找相似问题

| 论文中可能受影响的判断 | 条目 | 涉及论文 | 推荐对照阅读 |
|---|---:|---:|---|
| A　测量、标签与终点定义 | 8 | 8 | [定义与队列记录](cases/D12.md#issue-1) · [复合终点与竞争风险](cases/D15.md#issue-4) |
| B　对照选择与比较公平性 | 11 | 10 | [能补的对照](cases/D09.md#issue-3) · [已经结束的试验](cases/D07.md#issue-1) |
| C　统计量与不确定性 | 13 | 10 | [模型拟合与区分能力](cases/D14.md#issue-3) · [实际验证事件数](cases/D11.md#issue-1) |
| D　外部验证与适用范围 | 5 | 5 | [按任务拆分地域范围](cases/D09.md#issue-1) · [个体预测与组别区分](cases/D16.md#issue-1) |
| E　混杂、选择与因果解释 | 6 | 5 | [漏掉的协变量](cases/D03.md#issue-1) · [权重覆盖不到的选择](cases/D08.md#issue-1) |
| F　主张边界与措辞 | 7 | 6 | [随访不足](cases/D03.md#issue-3) · [从局部结果推及整个领域](cases/D13.md#issue-4) |
| G　可复核性、呈现与编辑要求 | 14 | 10 | [发布版本与输入](cases/D05.md#issue-3) · [编辑指示的强弱](cases/D11.md#issue-4) |

每条按主要争议归入一个主题。每篇选 4 条以兼顾不同设计、回应方式和后续反馈。表中的论文数按主题内不同 DOI 计算，跨主题会重复。选例偏重能改变处理建议的争议，不能用来估计某类问题的发生率或某个策略的成功率。

### 哪些问题会被继续追问

在 9 篇论文的 15 条记录中，**同一位审稿人明确继续追问同一问题**。以下四组按追问时还缺什么归纳，每条只列一次。分组为事后分析，供起草前自查。

| 还缺什么 | 最值得回头查的地方 | 对应记录 |
|---|---|---|
| 具体变量、定义或输入还没交代清楚 | 按结局列协变量，追踪诊断编码与组合指标计算顺序 | [D03.1](cases/D03.md#issue-1) · [D12.1](cases/D12.md#issue-1) · [D14.2](cases/D14.md#issue-2) |
| 补做的比较仍无法区分竞争解释 | 检查哪一个因素真正变化、参照集合、仍未覆盖的人和误差 | [D04.1](cases/D04.md#issue-1) · [D04.2](cases/D04.md#issue-2) · [D10.3](cases/D10.md#issue-3) · [D12.2](cases/D12.md#issue-2) · [D14.4](cases/D14.md#issue-4) |
| 已承认限制，关键句仍可能引起误解 | 重新核对摘要、讨论中的时间范围、目标人群与因果动词 | [D03.3](cases/D03.md#issue-3) · [D13.4](cases/D13.md#issue-4) · [D15.1](cases/D15.md#issue-1) |
| 读者仍看不到证据或无法重建结果 | 核对版本、输入、分组数据点、默认工作表和图注 | [D05.3](cases/D05.md#issue-3) · [D16.1](cases/D16.md#issue-1) · [D16.2](cases/D16.md#issue-2) · [D16.3](cases/D16.md#issue-3) |

其余 49 条中，9 条有针对该项的直接评价，27 条仅有整轮评价，11 条未配到后续，2 条涉及相关但有区别的问题。[D02.1](cases/D02.md#issue-1) 的同一审稿人换了比较对象，[D02.2](cases/D02.md#issue-2) 则来自不同审稿人。每条按当次答复之后最相关的一次反馈归类。后续答复及更晚的评价另列。整篇接收、笼统致谢和未再提及都不能证明单项处理得到了确认。

### 如何使用证据

1. **只有来信时**，先读卡片的明确意见、可能受影响的判断和证据缺口。从“先查什么”里挑一两项能改变建议的材料，优先要原句、模型说明或对应结果。保留“要求”“建议”“例如”“至少”的区别。
2. **拿到材料时**，把作者已经做过的事和仍需做的事分开。如果记录不足以支持原主张，写清还可以保留什么，提出一个可行的补证或收窄方案。用同主题下的反例检查方案是否过度。
3. **准备回复时**，逐项核实实际完成的动作、结果方向及不确定性、修改前后句和当前稿位置。没有看到修改稿时，只能说作者报告做了什么。若列为以后再做，应注明本轮未完成。
4. **复审时**，回到对方这次仍在问的部分。如果审稿人改为质疑其他比较对象，另立问题。出现具体编辑指示时，把原句及所处轮次单独保留。

### 样本和核对边界

- 来源为本地开发组 D01–D16 的 16 份公开审稿记录（645 页）与 16 份发表版（402 页），涉及 6 本期刊。8 篇测试论文未用于本阶段归纳。未将开发样本的历史回复写入现有 Skill。
- 一个条目对应一处可讨论的争议，允许同一修订动作回应多个问题。每篇保留文件中的轮次顺序和缺页、删节或转录提示。版本 0 有时属于投稿前咨询，例如 [D01](cases/D01.md#中文)。[D14](cases/D14.md#中文) 提到此前未公开的评议，无法复原完整首轮。
- 中英文均为归纳或转述。英文短语是查找原文的线索，PDF 页码从文件第一页算起。未取得全套投稿版本、所有独立补充文件及运行环境。发表版可证实当前表述，不能据此反推何时改动，或断言修改导致接收。
- 64 条都链接了相关发表版位置，其中 [D02.3](cases/D02.md#issue-3) 的染色分项结果、[D06.4](cases/D06.md#issue-4) 的补图内标记、[D11.4](cases/D11.md#issue-4) 的移图对应关系只能核实一部分。其余条目同样只就所列位置陈述，无全稿验证或代码复跑结论。
- 维护方法和页码核查见[数据说明](maintenance.md#中文)。这些案例支持开发假设。对陌生稿件是否有实际帮助，还需要用留出材料检验。
