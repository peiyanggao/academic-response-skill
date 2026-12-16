# Statistical inference and uncertainty / 统计推断与不确定性

[English](#english) · [中文](#中文)

## English

Find the words that make a claim, then identify the corresponding estimate, comparator, unit, sample and interval. Decide what quantity is compared before considering another test.

| Claim | Checks that could change the conclusion |
|---|---|
| Larger, more precise or significantly better | Examine magnitude, precision and tests of differences separately. Compare widths on a common scale at the same interval level. A smaller P value cannot establish greater precision (D14.1). Overlap of separate intervals cannot replace a direct difference and its uncertainty. Measurements on the same subjects are paired. |
| Leading or ranked first | Distinguish individual results, averages and populations. Average improvement across traits cannot establish improvement for every trait (D10.2). If uncertainty changes ranks, report the order of point estimates and its uncertainty (D05.1). |
| Clearly better prediction | Check the likelihood ratio test’s reference model and nesting. Improved fit or separate intervals cannot substitute for a test of the C-index difference (D14.3). Compare coverage and width together at matched sizes for interval prediction (D06.1). |
| Adequate validation or reliable slopes | Inspect validation events and intervals for threshold performance alongside total enrollment (D11.1). Individual slopes require measurement counts and spacing per person. Total follow-up gives only the first-to-last span (D12.3). |
| Equal effects or a stronger effect in one group | Adjustment, the main age effect, subgroup estimates and interactions answer different questions. A question about age alone need not trigger an interaction analysis (D07.3). Check direct contrasts and intervals for group differences. Significance in only one group cannot establish a difference. Nonsignificance cannot establish equivalence (D08.4). |
| Benefit changes over time | Identify the risk set, time origin, denominator and effect scale for each period. A cumulative absolute difference at a fixed time in the original population can coexist with a period-specific relative effect among those still at risk (D08.2). |

Check the table headings and formula. An unweighted mean of unit-specific proportions weights units equally, which can give people unequal weights. Before reporting an overall individual proportion, establish the basis for pooling counts or verify the weights and target population. Keep the reported unit when only a mean is available. For changes in a gap, check direction, reference and observation period. A moving reference can mimic real change.

### What would “adequate power” mean here?

Start with one question. Which effect, for which comparison, would change the conclusion? Keep the design calculation, the precision of the observed estimate and any retrospective calculation separate. For a simple request to identify the sample, give counts at each independent level first.

| What the reviewer says | Where to look and when to stop |
|---|---|
| “I get a much larger sample size.” | Align the target contrast before changing software. A main effect over repeated visits can differ from the change at the final visit. Compare assumptions about the effect, timing, correlation, allocation and attrition. Label any calculation still pending. |
| “How were changes to the target justified?” | Identify the plan version, interim information available, decision and scope. Separate the planned sample, revised target and participants actually analysed. Explain what stayed unchanged. |
| “Does that rule out a meaningful difference?” | Show the estimate and interval for the requested contrast relative to the difference that matters. If the interval allows a meaningful effect, say so. A null result alone cannot establish equivalence. |
| “Is the secondary comparison powered too?” | Check the sample, endpoint and target used in the original design. Describe the precision available for the actual subset. Avoid assigning it the primary study’s power. |
| “How did you calculate power?” | State when the inputs became available. If the observed estimates were used, label the calculation retrospective. A calculation restricted to detected effects cannot independently validate the design. When the latest request is only for that qualification, identify the amended sentence if verified. |

**Fictional reply for an already checked revision.** “The calculation in Methods used the observed effects from the selected comparisons. We now describe it as retrospective. It cannot establish the original study’s ability to detect a prespecified effect.” If the record only confirms the inputs, give the first sentence and its limitation. Keep the proposed edit outside the letter.

### Can an alternative analysis answer the request?

Suppose a reviewer writes “Please use a mixed model to address repeated visits.” Separate the source of dependence from the requested method. Which visits belong to the same person? Which people share a site? Is the question about an average difference across people or a difference conditional on a person’s characteristics? Name the contrast, scale and uncertainty for the analysis actually run. Verify the handling of each relevant level. Some models give different interpretations even with identical data.

**Fictional reply when the checks support it.** “Visits from the same participant may be correlated. We used generalized estimating equations with participant as the cluster because our question concerns the population-average difference in the probability of attendance. Table 2 reports that difference and its confidence interval. We have not estimated person-specific effects.” This wording requires an actual probability difference in the table. A coefficient on a log-odds scale needs a separate interpretation. If the editor requires a specific model, discuss the remaining request explicitly. If only the dependence is in question, show where it was handled before proposing new work.

### Which error rate is being requested?

Identify the family of tests and the decision being made. Suppose a reply plots the fraction of all observations in each bin that pass a common threshold. A question about the expected fraction of false findings among those selected within a bin has a different denominator. Label exactly what was calculated. If a new rule replaced the original analysis, give the results under the new rule and say whether the earlier uncertainty was assessed. Keep exploratory and confirmatory claims separate.

### Could the denominator alone explain a change?

Check both raw numerators, denominators, inclusion rules and the calculation at full precision. Hold other inputs fixed and vary just the denominator. If an unchanged numerator reproduces the displayed figure, the explanation is compatible. To say it was the only change, verify the other inputs and rules against both versions. Even equal counts need not represent the same people.

For simple unweighted percentages from integer counts rounded to nearest, the optional [count checker](../scripts/percentage_counts.py) gives inclusive ranges. From the skill directory run `python3 scripts/percentage_counts.py 4.8 10000 4.7 10100` with the original decimal places. This gives 475–485 and 470–479 when both half-unit endpoints are allowed. Report the overlap and the remaining ambiguity. A single shared value does not force equality unless both ranges contain only that value.

Specify `--ties half-up` or `--ties half-even` only when documented. Use `--old-count` or `--new-count` for known counts. Disjoint ranges rule out the same count under the assumptions. An empty range calls for checking transcription, scale, rounding or weighting. Skip this calculation for adjusted estimates, weighted averages, truncation and rates with repeated events per unit.

### Does the interval belong to the reported quantity?

Verify the unit and construction of error bars. The range across random runs, a sampling confidence interval and an individual prediction interval answer different questions. Adding an interval in the text leaves the original figure’s error bars to be defined.

For a difference, ratio, weighted sum or area, trace the calculation through the final transformation. Check whether uncertainty uses the joint estimates, including dependence, or just separate endpoints. Two pointwise limits alone do not establish coverage for an aggregate. Look for the covariance calculation or the complete contrast within each appropriate resample. If the implementation is sound and the description is incomplete, amend the description. If only the prose is available, identify the calculation to verify before recommending a rerun.

After an additional analysis, put both estimates on the same scale. Check the sign, magnitude, interval, sample and target. Null values are usually 0 for differences and 1 for ratios. Check for log scales. If the interval contains the null, describe directions compatible with the data and leave the possibility of an effect open. Separate intervals alone cannot establish statistically significant attenuation.

When a figure indicates significance but the table interval crosses zero, match the dataset, worksheet and color rules (D16.2) before inferring a calculation error. Explaining a change requires a separate contrast. For a single factor or alternative estimator, see D10.3 and D13.3 in [controls and sensitivity analyses](comparison.md#english). Thirteen issues from ten papers in total.

## 中文

找出稿件里的判断词，再找它对应的估计量、对照、单位、样本和区间。先判断比较的是哪个量，再决定是否有必要追加检验。

| 文稿声称 | 能改变结论的核查 |
|---|---|
| 更大、更精确、显著更好 | 点估计大小、估计精度和差异检验分别判断。相同尺度与区间水平下看宽度。较小的 P 值不能证明更精确（D14.1）。两个独立列出的区间是否重叠，不能代替直接差值及其不确定性。同一批对象有配对依赖 |
| 领先或排名第一 | 对齐单项、平均值和人群层次。跨性状平均改善不能覆盖每个性状（D10.2）。若名次随不确定性波动，改报点估计的排序及不确定性（D05.1） |
| 模型预测明显改善 | 核对似然比检验的参照模型和嵌套关系。拟合改善不能替代 C 指数差异检验，各模型分别有区间也不够（D14.3）。区间预测要同时给覆盖率与宽度，并按相同规模比较（D06.1） |
| 验证充分、斜率可靠 | 验证集实际事件数、阈值性能区间比总人数更直接（D11.1）。个体斜率还需每人测量次数和间隔。总随访跨度只说明首尾距离（D12.3） |
| 各组效果相同或某组更强 | 协变量调整、年龄主效应、按组估计和交互作用回答不同问题。只问年龄本身时不强加交互分析（D07.3）。若比较组间差异，查直接对比与区间。不能用一组显著另一组不显著推断有差异，也不能把未显著当成等效（D08.4） |
| 获益随时间变化 | 标记每一时段的风险集、起点、分母和效应尺度。原人群固定时点的累计绝对差与仍在风险集中的分时段相对效应可以同时成立（D08.2） |

先核对表头和计算式。若每个单位各有一个比例，等权平均时每个单位权重相同，个体权重可能不同。要写成所有个体中的比例，须明确合并分子和分母的依据，或核实权重与目标人群。只给均值时沿用原单位。比较差距还要确认变化方向、参照和观察期，避免把参照变化解释成真实变化。

### 对方说统计效力不足，具体担心什么

先问一个问题。在哪项比较中，多大的效应会改变结论？把设计期计算、实测估计的精度和事后回算分别处理。如果只问样本怎么数，先按独立层级报告数量。

| 对方怎么问 | 查什么，何时可以停 |
|---|---|
| “我复算得到的样本需求大得多。” | 换软件前先核目标。多次随访的总体效应和末次相对基线变化的组间差异可能不同。对齐效应、时间、相关性、分配与脱落假设。尚未复算就明说。 |
| “为什么中途调整目标？” | 核版本、期中可见信息、决定和范围。分列原计划、修订目标和实际分析人数，说明哪些没变。 |
| “这能排除有实际意义的差异吗？” | 给出对应比较的估计和区间，说明与关注差异的关系。如果区间仍允许有实际意义的效应，就如实说明。未检出差异不能单独证明等效。 |
| “次要比较也有这样的功效吗？” | 先核原设计对应的样本、终点和目标，再答实际子集能达到的精度。不能沿用主研究的功效。 |
| “效力怎么算的？” | 说明何时得知输入参数。若来自本次观测，标注为事后计算。仅对已检出的效应回算，不能独立验证原设计。若最新一轮只要求这句限定，核实修改后给出位置即可。 |

**虚构示范，假设已核对修改。** “方法中采用所选比较的实测效应量进行计算。我们现已标明这是事后计算。它不能证明研究原设计对预设效应具有相应的检出能力。” 若仅确认过输入，只说第一句和适用限制，拟改内容放在信外。

### 能否改用另一种分析回答同一个问题

例如审稿人写道“请用混合模型处理重复访视”。先找出相关性来自哪里，再看指定方法要解决的问题。哪些访视来自同一人？哪些人又来自同一中心？关心的是人群平均差异，还是给定个体条件后的差异？列清实际分析的比较、尺度及不确定性，核实每一层相关性如何处理。即使用同一批数据，换模型也可能改变结果的含义。

**虚构示例，仅在相应事实均已核实时使用。** “Visits from the same participant may be correlated. We used generalized estimating equations with participant as the cluster because our question concerns the population-average difference in the probability of attendance. Table 2 reports that difference and its confidence interval. We have not estimated person-specific effects.” 此处表 2 必须确实给出概率差。若表内只有对数优势比尺度上的系数，就要另作解释。若编辑指定必须给某个模型，要明确回应尚未满足的部分。若只问有没有考虑相关性，先指出现有分析在哪里处理了它，再考虑是否补算。

### 对方想知道哪一种错误率

先找检验集合和判定目标。例如回信画出各区间内超过统一阈值的观测占该区间全部观测的比例。若对方问各区间已选结果中预期错误的份额，分母就不同。明示实际计算的量。若用新判据替换了原分析，给出新判据下的结果，另答是否评估过旧分析的不确定性。分开探索性和确认性主张。

### 能否只归因于分母变化

核对两版原始分子、分母、纳入规则和未舍入的计算过程。固定其他输入，只换分母复算。用相同分子能复现显示值，只能说明这一解释可行。要认定只有分母变了，还需对照两版其余输入与规则。计数相同也不保证成员相同。

仅对未加权整数计数得到、按最近值舍入的简单百分比，可用[计数核查工具](../scripts/percentage_counts.py)求整数闭区间。在技能目录运行 `python3 scripts/percentage_counts.py 4.8 10000 4.7 10100`，保留原小数位。中点两端都允许时，对应范围为 475–485 和 470–479。报告交集及仍有的歧义。即使交集只有一个数，也要两个范围都仅含该值才能推出计数相同。

仅在已知舍入规则时指定 `--ties half-up` 或 `--ties half-even`。已知计数可传 `--old-count` 或 `--new-count`。范围不相交时，在上述假设下可排除分子相同。范围为空，先查录入、单位、舍入或权重。调整后估计、加权平均、截尾取数和单个单位可多次发生事件的率不套用此法。

### 区间是否对应报告的量

核对误差线的计算单位和构造方法。多次随机运行的极差、抽样置信区间和个体预测区间回答不同问题。正文新增的区间不能替代旧图误差线的定义。

涉及差值、比值、加权和或曲线下面积时，沿计算过程追到最后的变换。检查不确定性是否考虑了各估计之间的依赖，还是只用分开的端点。仅有各点的上下限不能证明汇总量的区间覆盖率。找协方差计算，或看每次适当重抽样是否都算出完整对比量。实现有依据、文字没写清时补说明即可。只有文字时，先指出哪一步需要核实，再决定是否值得重跑。

补分析回报后，把原估计与新估计放在同一尺度上核对符号、幅度、区间、样本与目标是否变化。差值类无效值一般为 0，比值类一般为 1。核对是否在对数尺度。区间涵盖无效值时，说明数据允许哪些方向，不据此断言没有作用。若只比较两个估计各自的区间，不能断言衰减本身具有统计显著性。

图中标为显著而表内区间跨零时，先查数据集、工作表和标色规则是否对应（D16.2），再判断是否有计算错误。解释估计变化的原因需另有对照。要研究单个条件的贡献或替代估计模型时，参考[对照与敏感性分析](comparison.md#中文)中的 D10.3 和 D13.3。以上合计 13 条、10 篇。
