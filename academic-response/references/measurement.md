# Measurement, labels and endpoints / 测量、标签与终点

[English](#english) · [中文](#中文)

## English

Find the step in the Methods that turns a raw record into a measure, then the conclusion that depends most on that measure. If the comment only says “reliable” or “valid,” identify the question at stake.

| Question | What to check first | How it changes the advice |
|---|---|---|
| Are repeated measurements stable for the same subject? | Distinguish independent acquisitions, relabeling and rerunning the same input. Identify what each metric compares. | Stable reruns establish repeatability of that step alone. Systematic error may recur. Variation between people in a group may include genuine individual differences. |
| Are boundaries or labels accurate? | Check the reference, annotator independence, adjudication and where failures cluster. | Dice measures overlap with a specified reference. Agreement with a biased reference offers limited evidence of accuracy. Label errors may affect algorithms differently even with shared labels (D09.2). |
| Does error threaten the main finding? | Trace affected regions into variables, denominators, group assignments and filters. Does error vary by group or exposure? | Map the path from error to result. Local simulations cannot guarantee preservation of sharp regions in real full images (D02.2). Limit stability claims to tested motion magnitudes (D04.3). |
| Can a negative control or ratio represent the original measure? | Inspect stratified results for the numerator, denominator and ratio separately. | Smaller differences in the ratio cannot establish that original concentrations are unaffected (D03.4). |

**Before excluding low-quality measurements, compare the units analyzed.** In separate regional models, dropping other regions may leave a coefficient unchanged by design. For a total or proportion across all regions, removing a region changes the outcome or denominator. For participant exclusions, examine sample composition. State the original question, what the rerun answers and how they differ before comparing estimates and uncertainty.

**Could a display choice affect the estimate?** Trace the plotted coordinates through both computation and human decisions. If the estimate came from the original measurements and the plot was made after selection, explain that order. If someone used the plot to choose observations, compare the selected sets before saying the estimate is unaffected. An unchanged data file cannot settle a change in selection.

### Disputed definitions

- For unclear diagnoses or events, request the rules and fields for each cohort. A citation cannot establish whether original records distinguish subtypes (D12.1). Check double counting across components of a composite outcome. Component proportions cannot establish component-specific predictive performance (D11.2).
- For competing events such as death, distinguish the probability of a specific event before death from the probability of either event. State the handling in the main and supplementary analyses (D15.4).
- Reconstruct transformations of a composite score in their actual order. Averaging raw differences before standardization can leave high-variance components influential. Correlation with the total alone cannot demonstrate equal contributions (D14.2).

These eight issues come from eight development papers. In a separate prototype case 001, reviewer 3 of Yu and colleagues first questioned subregional segmentation and subsequent inference, then low test-retest reliability in some subregions. The authors restricted the analysis and revised their interpretation of the SCN. Subregions were modeled independently, so unchanged coefficients for retained regions cannot establish the accuracy of excluded regions. See the [paper](https://doi.org/10.1038/s41586-026-11305-w) and [public review](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41586-026-11305-w/MediaObjects/41586_2026_11305_MOESM3_ESM.pdf), PDF pp. 4–5, 55–57 and 82–84.

## 中文

先找方法中从原始记录得到指标的那一步，以及最依赖该指标的一句结论。评论只说 “reliable” 或 “valid” 时，先分辨下面哪项判断受到质疑。

| 想知道什么 | 先核对什么 | 会如何改变建议 |
|---|---|---|
| 同一对象重复测量是否稳定 | 区分独立重复采集、重新标注和重复运行同一输入，核对每个指标比较的对象 | 重复运行稳定只说明这一步可重复。系统性偏差可在每次测量中重复出现。同组不同人的变异还可能包含真实个体差异 |
| 边界或标签是否准确 | 参照如何获得、标注者是否独立、争议如何裁决、失败集中在哪些对象 | Dice 可描述与指定参照的重叠。参照本身有偏时，两者一致也难证明准确。用同一批标签比较算法仍要考虑误标对各法的影响（D09.2） |
| 误差是否威胁主要判断 | 受影响部位进入了哪些变量、分母、分组或筛选步骤，误差是否随组别或暴露变化 | 先画出从误差到结果的路径。局部模拟不能保证真实整图中的清晰区域不受影响（D02.2）。仅在验证过的运动幅度内主张稳定（D04.3） |
| 阴性对照或比值能否代表原量 | 分开核对分子、分母与比值的分层表现 | 比值差异减弱不能证明各原始浓度都不受影响（D03.4） |

**排除低质量测量前，先比较分析对象。** 各区域分别建模时，去掉别的区域后相同模型得出相同系数可能是必然的。若原结局是所有区域的总量或比例，删除一个区域会改变结局或分母。若剔除的是受试者，要检查样本构成。说明原问题、复算实际回答的问题及二者的差别，再比较估计和不确定性。

**改图会不会改变估计？** 沿着绘图坐标查两件事，一是坐标有没有进入计算，二是有人是否据图作了取舍。如果先选定对象、用原始测量计算，最后才出图，就写明顺序。若曾看图选样，先核对选入对象是否改变，再判断估计是否受影响。数据文件没变也可能选入了不同对象。

### 定义争议

- 诊断或事件定义不清时，索取各队列的判定规则和字段。引文无法解决原记录能否区分不同类型的问题（D12.1）。复合结局分项先核对重复计数，构成占比也不能说明分项预测性能（D11.2）。
- 讨论死亡等竞争事件时，先确定目标是某类事件在死亡前发生的概率，还是死亡与该事件任一出现的概率。两者对应不同结局。写明主分析、补分析各自如何处理（D15.4）。
- 复合分数要按实际顺序还原变换。把原始差值平均后再标准化仍可能受高方差成分影响。成分与总分的相关性不能单独证明贡献相同（D14.2）。

以上 8 条来自 8 篇开发论文。另有原型案例 001。Yu 等的研究中，审稿人 3 先问亚区分割和后续推断，随后追问部分亚区重测可靠性偏低。作者限制分析范围并调整对 SCN 的解释。该情境中亚区独立建模，不能把保留项系数不变当作被排除亚区准确的证据。见[论文](https://doi.org/10.1038/s41586-026-11305-w)及[公开审稿](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41586-026-11305-w/MediaObjects/41586_2026_11305_MOESM3_ESM.pdf)，PDF 第 4–5、55–57、82–84 页。
