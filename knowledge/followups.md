# How issues carry into the next round / 同一争议如何进入下一轮

[English](#english) · [中文](#中文)

## English

[Library](README.md#english) · [All issues](index.md#english)

Here the same reviewer pursued the same issue. Each entry starts with the selected comment, which may itself come from re-review. Open an ID for original pages and the publication. Feedback covers only the visible record. Missing assessments remain unknown.

### [D03.1](cases/D03.md#issue-1-en) · One covariate missing from the list

**Question**　The reviewer asked whether group comparisons and correlations accounted for age, sex, education and APOE.

**Reply**　The initial reply reported adjustment for age and sex, with education added for cognitive outcomes.

**Follow-up**　R2 flagged the missing APOE term and asked about genotyping and presentation in the main figures.

**Next steps**　The authors reported adding APOE status to the main analyses and updating the text, figures, tables and methods. R2 broadly endorsed the revisions and pointers in version 2.

**What remains**　Check covariates for each outcome. Adjustment in one model cannot establish coverage across analyses.

### [D03.3](cases/D03.md#issue-3-en) · A prediction request with limited follow-up

**Question**　The reviewer proposed a time-to-cognitive-decline analysis with hazard ratios.

**Reply**　The authors reported insufficient prospective follow-up for the proposed analysis.

**Follow-up**　R3 asked for the limitation to be prominent in the abstract and discussion.

**Next steps**　The authors expanded the limitations and explained that space constraints prevented an addition to the abstract. R3 broadly endorsed the response in version 2.

**What remains**　Disclose both the outstanding analysis and the unchanged abstract. A staging association cannot validate prospective prediction.

### [D04.1](cases/D04.md#issue-1-en) · A fold increase at equal acquisition time

**Question**　The reviewer questioned whether noise was fairly matched between two- and three-input systems.

**Reply**　The authors described checks of frame averaging and the intensity signal-to-noise ratio.

**Follow-up**　R2 still questioned the equal-time comparison and the gain from averaging.

**Next steps**　The authors withdrew the claim of a twofold sensitivity increase. R2 gave a favorable overall assessment in the final round.

**What remains**　Equal averaging counts can yield different noise levels. Check the derivation before keeping the factor.

### [D04.2](cases/D04.md#issue-2-en) · Are the control parameters realistic?

**Question**　The reviewer considered the laser jitter model unrealistic and suggested removing it.

**Reply**　The authors discussed jitter with and without a clock.

**Follow-up**　R2 requested comparison under better conditions and flagged insufficient information to reproduce the simulation.

**Next steps**　The authors reported removing Extended Data Fig. 3e and the jitter claim. R2 gave a favorable overall assessment in the final round.

**What remains**　Parameter provenance leaves representativeness open. Add a fair comparison or withdraw the overstatement.

### [D05.3](cases/D05.md#issue-3-en) · Can evolving code reproduce a specific estimate?

**Question**　The reviewer requested verifiable analysis code despite data-sharing constraints.

**Reply**　The authors provided a GitHub repository.

**Follow-up**　After inspecting it, R3 requested a version tag, corrections to local and external paths, input dates and dependency details.

**Next steps**　The authors reported tagging the version, switching to local inputs and documenting the data date and INLA version. No further assessment of this reply was matched.

**What remains**　Repository availability, usable dependencies and a successful external rerun are separate checks. The code was not independently run.

### [D10.3](cases/D10.md#issue-3-en) · Did the simulations vary the factor in question?

**Question**　The reviewer requested simulations to examine how sample size, heritability and other conditions affect performance.

**Reply**　The initial reply reported adding simulations without specifying a within-population size comparison here.

**Follow-up**　The reviewer flagged the missing sample size contrast within one target population.

**Next steps**　The authors reported halving the discovery sample size in the original setting and adding other scenarios. R2 had no further comments.

**What remains**　More scenarios cannot replace direct variation of the factor under scrutiny.

### [D12.1](cases/D12.md#issue-1-en) · Clinical terminology and cohort codes

**Question**　The reviewer asked how the clinical syndrome relates to biological classification.

**Reply**　The authors first supplied a clinical definition and references.

**Follow-up**　R1 still found the terminology ambiguous.

**Next steps**　The authors explained coding granularity and added diagnostic tables for both cohorts and operational definitions. No further assessment of this reply was matched.

**What remains**　Citations cannot replace event ascertainment rules. Acknowledge residual heterogeneity when records require categories to be combined.

### [D12.2](cases/D12.md#issue-2-en) · What happened to people without observed onset?

**Question**　The reviewer questioned selection from observing only progressors, including the role of death and unobserved onset.

**Reply**　The authors emphasized sensitivity analyses and model specification.

**Follow-up**　R1 still requested a direct account of loss to follow-up and death.

**Next steps**　The authors reported expanding the discussion. No further assessment of this reply was matched.

**What remains**　Specify what the sensitivity analysis varied. It cannot rule out all attrition bias.

### [D13.4](cases/D13.md#issue-4-en) · Do selected phenotypes support broad recommendations?

**Question**　The reviewer questioned the need for within-sibship designs for most phenotypes.

**Reply**　The authors identified potentially affected phenotypes, acknowledged limited evidence for all phenotypes and suggested within-sibship sensitivity analyses.

**Follow-up**　R2 again raised phenotype selection and overgeneralization, quoting specific sentences.

**Next steps**　The authors narrowed the abstract and discussion, restricting the recommendation to particular phenotypes. R2 explicitly acknowledged the narrower conclusions.

**What remains**　Avoid universal recommendations from a few affected settings. Other settings could also be affected.

### [D14.2](cases/D14.md#issue-2-en) · Order of operations for the composite score

**Question**　The reviewer asked whether standardization preceded combination and what the consequences were.

**Reply**　The authors averaged unstandardized age gaps, then standardized the individual and combined scores.

**Follow-up**　R3 requested correlations between components and the composite and the calculation of predicted age.

**Next steps**　The authors added figures and methods. R3 had no further comments in version 2.

**What remains**　Explain the consequences as well as the order. Correlations describe structure without establishing equal contributions.

### [D14.4](cases/D14.md#issue-4-en) · How the background set changes enrichment

**Question**　The reviewer requested the background set for enrichment analysis.

**Reply**　The authors reported using the complete gene set from each database.

**Follow-up**　Based on the reply, R3 requested a background restricted to what the platform could measure.

**Next steps**　The authors showed weaker enrichment with the platform background, retained the original analysis and added a limitation. R3 had no further comments in version 2.

**What remains**　Disclose any weakening in the alternative analysis. Explain which question each background addresses and justify the primary choice.

### [D15.1](cases/D15.md#issue-1-en) · Keeping a design term while limiting causal language

**Question**　The reviewer questioned the natural experiment label and causal wording and requested a direct account of residual confounding.

**Reply**　The authors justified the term under their definition and argued that the design reduces some biases.

**Follow-up**　R1 still suggested removing the term and identified causal implications passage by passage.

**Next steps**　The authors explained why they wished to keep the term and further distinguished design from causal inference. No further assessment of this reply was matched.

**What remains**　Disagreement about terminology can stand. Address assignment, unmeasured factors and each instance of causal wording directly.

### [D16.1](cases/D16.md#issue-1-en) · Age groups and individual predictions

**Question**　The reviewer flagged systematic prediction shifts and asked about limitations on external use.

**Reply**　The authors discussed cell type similarity and overlap in measurement panels across datasets.

**Follow-up**　R3 requested true versus predicted ages and queried poor performance for some cells.

**Next steps**　The authors added plots and acknowledged only three age values and poorer performance for some cells. No further assessment of this reply was matched.

**What remains**　A positive correlation can accompany large absolute errors. Report group separation, error and systematic shifts separately.

### [D16.2](cases/D16.md#issue-2-en) · Check the worksheet when intervals and colors disagree

**Question**　The reviewer suggested reporting intervals for correlations and interpreting their magnitude.

**Reply**　The authors added an interval table and removed P values from some figures.

**Follow-up**　R5 identified an apparent conflict between figure and table.

**Next steps**　The authors explained that the default sheet held another dataset. They reported setting the index as the default and displaying intervals in the figure. The final page transcribes R5’s overall approval.

**What remains**　Check datasets, worksheets, rows, columns and color rules before recalculating. State what remains unchecked if a separate supplementary table is unavailable.

### [D16.3](cases/D16.md#issue-3-en) · Separate cross-validation and a shared test set

**Question**　The reviewer requested comparison with an existing clock on the same dataset and said the results were hard to find.

**Reply**　The authors showed six shared cell types, described cross-validation on each clock’s own training data and explained the difficulty of a common evaluation.

**Follow-up**　R5 requested scatterplots.

**Next steps**　The authors reported adding figures and intervals and pointed to other dot plots. The final page transcribes R5’s overall approval.

**What remains**　Plots improve readability. A direct comparison on one validation set remains missing. Disclose differences in modality, feature overlap and populations.

## 中文

[回到知识库](README.md#中文) · [全部争议](index.md#中文)

这里仅收录同一审稿人继续追问同一争议的记录。每条从所选意见开始，当次答复可能已是复审。点击编号可查原页和发表版。后续评价仅限当前记录，未配到时保留未知。

### [D03.1](cases/D03.md#issue-1) · 协变量清单漏掉一项

**当时问了什么**　要求说明组间比较和相关分析是否处理年龄、性别、教育及 APOE。

**当次答复**　首答报告调整年龄、性别，认知结局另加教育。

**继续追问**　R2 指出漏掉 APOE，要求说明分型及主图呈现。

**接下来怎么处理**　作者称已将 APOE 状态纳入主要分析，并更新正文、图表和方法。R2 在版本 2 总体肯定修订和定位。

**仍需留意**　逐个结局核对协变量表，不能把一个模型的调整范围写成所有分析都已覆盖。

### [D03.3](cases/D03.md#issue-3) · 随访不足的预测请求

**当时问了什么**　提出按认知下降时间做预测分析并给出风险比。

**当次答复**　作者说明可用的前瞻随访不足，无法完成所提分析。

**继续追问**　R3 要求摘要及讨论突出限制。

**接下来怎么处理**　作者扩写局限，说明篇幅限制下未在摘要补入。R3 在版本 2 总体肯定答复。

**仍需留意**　没有完成的分析和没有修改的摘要都要如实说明。分期关联不能代替前瞻性预测验证。

### [D04.1](cases/D04.md#issue-1) · 相同采集时间下的倍数主张

**当时问了什么**　质疑双输入与三输入的噪声比较是否真正匹配。

**当次答复**　作者说明帧平均及强度信噪比的检查。

**继续追问**　R2 仍质疑等时比较和平均增益。

**接下来怎么处理**　作者撤去固定两倍的灵敏度提升声明。R2 末轮总体认可。

**仍需留意**　同一平均次数和同一噪声水平并不等价。先检查推导前提再决定能否保留倍数。

### [D04.2](cases/D04.md#issue-2) · 对照参数是否现实

**当时问了什么**　认为用于比较的激光抖动模型不现实，建议移除。

**当次答复**　作者讨论带与不带时钟条件下的抖动。

**继续追问**　R2 要求与更好条件比较，并指出已有信息不足以复现模拟。

**接下来怎么处理**　作者报告删除扩展图 3e 及抖动表述。R2 末轮总体认可。

**仍需留意**　解释参数来源仍不能解决对照代表性。可补公平比较或撤回过强主张。

### [D05.3](cases/D05.md#issue-3) · 动态代码能否重建当次结果

**当时问了什么**　即使有数据共享限制，也希望有可复查的分析代码。

**当次答复**　作者给出 GitHub 仓库。

**继续追问**　R3 实际查看后要求版本标签、修正本地和外部路径、记录输入日期和依赖。

**接下来怎么处理**　作者报告已标记版本、改用本地输入、注明数据日期及 INLA 版本。本条未配到对这次答复的进一步评价。

**仍需留意**　仓库存在、依赖可用、外部人能重跑是三种不同状态。未独立执行代码。

### [D10.3](cases/D10.md#issue-3) · 模拟是否改变了被质疑的因素

**当时问了什么**　要求模拟数据以了解样本量、遗传力等条件如何影响表现。

**当次答复**　首答报告纳入模拟，此处未指明同一人群内的规模对照。

**继续追问**　复审指出没有同一目标人群的样本量对照。

**接下来怎么处理**　作者报告在原情境基础上把发现样本量减半并补充其他情形。R2 表示无进一步意见。

**仍需留意**　增加场景数不能替代直接改变被质疑的那个因素。

### [D12.1](cases/D12.md#issue-1) · 临床术语与队列编码

**当时问了什么**　要求界定临床综合征和生物学判断的关系。

**当次答复**　作者先补充临床定义和引用。

**继续追问**　R1 仍认为术语含混。

**接下来怎么处理**　作者说明编码粒度，增加两队列的诊断表和操作定义。本条未配到对这次答复的进一步评价。

**仍需留意**　引用不能替代事件判定流程。既有资料若不支持更细分型，应明说合并后仍有异质性。

### [D12.2](cases/D12.md#issue-2) · 未观察到发病的人去了哪里

**当时问了什么**　质疑仅观察到进展者时，死亡和未观察到发病者的选择影响。

**当次答复**　作者强调敏感性分析和模型设定。

**继续追问**　R1 仍要求正面交代失访和死亡。

**接下来怎么处理**　作者称扩充讨论。本条未配到对这次答复的进一步评价。

**仍需留意**　明确敏感性分析究竟改变了什么，不能据此宣称所有失访偏倚已消除。

### [D13.4](cases/D13.md#issue-4) · 有限表型能支持普遍建议吗

**当时问了什么**　质疑多数表型是否都需要同胞内设计。

**当次答复**　作者说明哪些表型可能受到影响，解释现有证据不足以对所有表型下结论，建议将同胞内分析用作敏感性分析。

**继续追问**　R2 再次指出表型选择和外推过宽，举出具体句子。

**接下来怎么处理**　作者收窄摘要和讨论，将同胞内敏感性分析的建议限定到特定表型。R2 明确认可结论范围已收窄。

**仍需留意**　不要从少数受影响的情境推广到所有应用，也不据此断言其他情境完全不受影响。

### [D14.2](cases/D14.md#issue-2) · 组合分数的计算次序

**当时问了什么**　要求说明组合之前是否标准化及影响。

**当次答复**　作者说明先平均未标准化年龄差，再对各项及组合分数标准化。

**继续追问**　R3 继续索要成分与组合的相关性以及预测年龄的算法。

**接下来怎么处理**　作者补图及方法。R3 在版本 2 无进一步意见。

**仍需留意**　给出顺序后还要解释后果。相关性可描述结构，不能单独证明各项贡献相同。

### [D14.4](cases/D14.md#issue-4) · 背景集合改变富集解释

**当时问了什么**　要求说明富集分析的背景集合。

**当次答复**　作者说明使用各数据库的完整基因集合。

**继续追问**　R3 根据回复要求换成平台可测背景。

**接下来怎么处理**　作者报告改用平台背景后富集减弱，展示复算结果，保留原分析并补写限制。R3 在版本 2 无进一步意见。

**仍需留意**　替代分析削弱结果时要如实写出。不同背景回答的问题不同，需为主分析选择给出理由。

### [D15.1](cases/D15.md#issue-1) · 保留设计术语时如何限制因果措辞

**当时问了什么**　质疑自然实验定性和因果措辞，要求正面说明残余混杂。

**当次答复**　作者按采用的定义说明为何使用该术语，论证设计可减轻部分偏倚。

**继续追问**　R1 仍建议删词，并逐段指出因果暗示。

**接下来怎么处理**　作者解释希望保留术语，进一步区分设计与因果推断。本条未配到对这次答复的进一步评价。

**仍需留意**　可对术语持不同意见。仍要正面回答分配机制、未测因素和文中每处因果措辞。

### [D16.1](cases/D16.md#issue-1) · 年龄分组与个体预测

**当时问了什么**　指出预测值存在系统偏移，询问外部使用的限制。

**当次答复**　作者讨论细胞类型相近和测量面板重叠程度对跨数据应用的影响。

**继续追问**　R3 要求看真实年龄与预测值，追问部分细胞的低表现。

**接下来怎么处理**　作者补图，承认只有三个年龄取值且部分细胞表现较差。本条未配到对这次答复的进一步评价。

**仍需留意**　相关为正不足以证明绝对误差小。要分开汇报分组区分、误差和系统偏移。

### [D16.2](cases/D16.md#issue-2) · 区间与颜色不一致时先查工作表

**当时问了什么**　建议相关性报告区间并解释大小。

**当次答复**　作者补区间表，移除部分图上的 P 值。

**继续追问**　R5 发现图表似乎冲突。

**接下来怎么处理**　作者解释默认工作表对应另一数据集，称已设索引为默认页，并在图中显示区间。末页转录 R5 的总体认可。

**仍需留意**　先核对数据集、工作表、行列和颜色规则，再判断是否要重算。未取得独立补表时保留核查范围。

### [D16.3](cases/D16.md#issue-3) · 各自交叉验证与共同测试集

**当时问了什么**　希望在相同数据集对照原有时钟，并指出没有找到比较结果。

**当次答复**　作者展示六种共有细胞类型的结果，说明两法在各自训练数据交叉验证及统一评估的困难。

**继续追问**　R5 要求补散点。

**接下来怎么处理**　作者称补图、加区间并指出其他点图的位置。末页转录 R5 的总体认可。

**仍需留意**　补图提高可读性，仍缺同一验证集上的直接对照。需披露模态、特征交集和人群差异。
