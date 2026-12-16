# Issue index / 争议索引

[English](#english) · [中文](#中文)

## English

[Library](README.md#english) · [Follow-ups](followups.md#english)

Issues are grouped by the main claim at stake. Open an ID for sources, replies, later feedback and limits. Each issue has one primary topic. Papers can appear under several topics.

### A · Measurement, labels and endpoint definitions

8 papers, 8 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D02.2](cases/D02.md#issue-2-en) | Local blur and uneven illumination | Find real full images, local simulations, evaluations of unaffected regions and the description of illumination correction separately. | Related issue from another reviewer |
| [D03.4](cases/D03.md#issue-4-en) | Renal function and different measures | Check the stratification threshold and inspect sample sizes, concentrations and ratios by stratum. | Overall assessment only |
| [D04.3](cases/D04.md#issue-3-en) | How much motion can be ignored? | Request motion magnitude, acquisition intervals and registration assumptions. Look for an upper bound in the claim. | Outcome unknown |
| [D09.2](cases/D09.md#issue-2-en) | What comparison can imperfect labels support? | Collect labeling procedures, annotator counts, dispute resolution and independent references for each dataset. Confirm the comparison target. | Outcome unknown |
| [D11.2](cases/D11.md#issue-2-en) | Components of the composite endpoint | Check definitions, counting units, overlap among support types and availability of component-specific model results. | Overall assessment only |
| [D12.1](cases/D12.md#issue-1-en) | Clinical terminology and cohort codes | Inspect diagnostic fields and event rules in both cohorts. Mark types the records cannot distinguish. | Same issue pursued |
| [D14.2](cases/D14.md#issue-2-en) | Order of operations for the composite score | Request the stepwise formula, units, dispersion of each component and final score entered into the model. | Same issue pursued |
| [D15.4](cases/D15.md#issue-4-en) | Death as a competing event or a composite component | Find the treatment of death, record coverage and target quantity in each primary and supplementary analysis. | Outcome unknown |

### B · Choice of controls and fair comparisons

10 papers, 11 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D01.2](cases/D01.md#issue-2-en) | Fixed scan parameters or matched contrast? | Get the acquisition settings for each group, participant matches and the exact caption. Mark the parameters varied to achieve the goal. | Overall assessment only |
| [D02.1](cases/D02.md#issue-1-en) | A new question about supervision after adding comparators | Tabulate images, labels and training procedures for each tool. Clarify whether the aim is practical tool selection or algorithm comparison. | Related issue from the same reviewer |
| [D04.1](cases/D04.md#issue-1-en) | A fold increase at equal acquisition time | Request calculations of signal, noise and averaging counts at equal acquisition times. Trace the factor to its derivation. | Same issue pursued |
| [D04.2](cases/D04.md#issue-2-en) | Are the control parameters realistic? | Check the source of jitter parameters, device configuration, best attainable conditions and corresponding simulation settings. | Same issue pursued |
| [D06.2](cases/D06.md#issue-2-en) | Comparing two inputs on the same traits | Find traits and cohorts with both inputs. Compare paired results by outcome type. | Overall assessment only |
| [D07.1](cases/D07.md#issue-1-en) | A new control arm after a trial has ended | Request the prespecified arms, actual stimulation conditions, blinding checks and the discussion sentence about the control. | Overall assessment only |
| [D09.3](cases/D09.md#issue-3-en) | Competing methods within a shared framework | List existing strategies, shared training data, framework and evaluation tasks. Identify missing strong baselines. | Item-specific assessment |
| [D10.1](cases/D10.md#issue-1-en) | Method constraint or implementation limit? | Check software versions, available variant sets and retained counts. Determine whether shared loci can be used for verification. | Overall assessment only |
| [D13.2](cases/D13.md#issue-2-en) | What problem would the requested software solve? | Separate within-sibship and between-family correlations. Check implementation, standard errors and estimates before and after excluding relatives. | Overall assessment only |
| [D14.4](cases/D14.md#issue-4-en) | How the background set changes enrichment | Request the background set in the Methods and a list of items actually measurable and eligible for analysis. | Same issue pursued |
| [D16.3](cases/D16.md#issue-3-en) | Separate cross-validation and a shared test set | Request training and validation sources for both methods, shared features and overlapping cell types. | Same issue pursued |

### C · Statistics and uncertainty

10 papers, 13 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D05.1](cases/D05.md#issue-1-en) | Can point estimates support a ranking? | Check the ranking metric, intervals for each estimate and examples of how ranks vary with uncertainty. | Item-specific assessment |
| [D06.1](cases/D06.md#issue-1-en) | The width cost of interval coverage | Compare training size, observed coverage, mean width and reference method results side by side. | Overall assessment only |
| [D07.3](cases/D07.md#issue-3-en) | Age adjustment and variation in effects by age | Check age coding and the age coefficient first. For effect modification, also look for the interaction and prespecified subgroups. | Overall assessment only |
| [D08.2](cases/D08.md#issue-2-en) | Absolute benefit and conditional relative effects | Identify the origin, window, denominator and scale for each measure. Check which calculations start from the original groups. | Item-specific assessment |
| [D08.4](cases/D08.md#issue-4-en) | Does sex adjustment answer a stratification question? | Compare the original model with stratified estimates and intervals. Check for claims about a difference or its absence. | Overall assessment only |
| [D10.2](cases/D10.md#issue-2-en) | Average advantage and trait-specific advantage | Request paired results by population, trait and cohort, intervals for direct differences and the aggregation method. | Item-specific assessment |
| [D10.3](cases/D10.md#issue-3-en) | Did the simulations vary the factor in question? | Request the sentence explaining performance and the simulation settings for sample size. Mark what else varied. | Same issue pursued |
| [D11.1](cases/D11.md#issue-1-en) | Fewer validation events than expected | Compare planned and observed event counts separately for development and validation. Check intervals at key thresholds. | Item-specific assessment |
| [D12.3](cases/D12.md#issue-3-en) | Number and spacing of repeated measurements | Request the distribution of measurements per person, adjacent intervals, total duration and minimum criteria by cohort. | Outcome unknown |
| [D13.3](cases/D13.md#issue-3-en) | Which quantity changed under a different model? | Check original estimates, relative attenuation and uncertainty separately for both models. | Overall assessment only |
| [D14.1](cases/D14.md#issue-1-en) | Does a smaller P value mean greater precision? | Align point estimates and intervals. Look for direct contrasts on the same sample and ranking words in the abstract. | Overall assessment only |
| [D14.3](cases/D14.md#issue-3-en) | Which claim does a likelihood ratio test support? | Check both models, the test target, interval source, numbers in figures and text and whether the C-index difference was estimated. | Overall assessment only |
| [D16.2](cases/D16.md#issue-2-en) | Check the worksheet when intervals and colors disagree | Compare the figure with its numeric table. Match datasets, row labels, intervals and color rules. | Same issue pursued |

### D · External validation and generalizability

5 papers, 5 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D02.3](cases/D02.md#issue-3-en) | How far can a result for one stain generalize? | Request training and validation samples and performance by imaging modality and stain. | Overall assessment only |
| [D09.1](cases/D09.md#issue-1-en) | Validation scope varies by task within one model | List training and validation sites and independence separately by task. Check each statement about generalization in the Results. | Overall assessment only |
| [D10.4](cases/D10.md#issue-4-en) | Population inclusion and independent splits | Check the target population count. Map sources and possible overlap of discovery, tuning and testing samples. | Overall assessment only |
| [D11.3](cases/D11.md#issue-3-en) | Can sites act on model predictions? | Request site-specific equipment, supplies, staff training and the actual pathway after risk identification. | Overall assessment only |
| [D16.1](cases/D16.md#issue-1-en) | Age groups and individual predictions | By cell type, list distinct true ages in external data, sample counts per group, individual predictions and errors. | Same issue pursued |

### E · Confounding, selection and causal interpretation

5 papers, 6 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D03.1](cases/D03.md#issue-1-en) | One covariate missing from the list | Obtain the model formula and sample size for each outcome. Check availability of age, sex, education and genotype separately. | Same issue pursued |
| [D05.2](cases/D05.md#issue-2-en) | An unusual year in the reference period | Check the length of the historical series, how unusual seasons entered the baseline and whether alternative windows exist. | Overall assessment only |
| [D08.1](cases/D08.md#issue-1-en) | Whom can censoring weights miss? | Check each risk set, the weighting variables and missing time-varying information. Separate time trends from changes in composition. | Item-specific assessment |
| [D12.2](cases/D12.md#issue-2-en) | What happened to people without observed onset? | Specify the handling of onset before enrollment, death, loss to follow-up and absence of onset. Identify who enters each sensitivity analysis. | Same issue pursued |
| [D15.2](cases/D15.md#issue-2-en) | A larger effect may indicate bias | Compare reasons for vaccination, matching, retained participants, baseline risks and possible selection pathways across groups. | Outcome unknown |
| [D15.3](cases/D15.md#issue-3-en) | Accepting the sensitivity analysis while disputing a threshold | Confirm the effect measure, conversion assumptions, estimate and interval. Ask about threshold justification and plausible confounder strength. | Outcome unknown |

### F · Scope and wording of claims

6 papers, 7 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D01.3](cases/D01.md#issue-3-en) | Imaging sequences missing from the demonstration | Check which other sequences were acquired, where attempts failed and which alternatives the reviewer allowed. | Overall assessment only |
| [D03.3](cases/D03.md#issue-3-en) | A prediction request with limited follow-up | Check blood collection and visit dates, post-collection event counts and available follow-up time. | Same issue pursued |
| [D04.4](cases/D04.md#issue-4-en) | Do older hardware limits apply to current methods? | Find the sentence describing the competing approach. Check hardware assumptions and reference dates. | Overall assessment only |
| [D08.3](cases/D08.md#issue-3-en) | An analogy beyond follow-up | Request the follow-up distribution, numbers remaining at each time and the sentence with the analogy. | Overall assessment only |
| [D13.1](cases/D13.md#issue-1-en) | Unbiased relative to which target? | Define the target quantity, estimator and assumptions connecting them. Identify remaining within-family influences. | Overall assessment only |
| [D13.4](cases/D13.md#issue-4-en) | Do selected phenotypes support broad recommendations? | List the phenotypes, examples with clear and limited effects and the scope qualifiers in the abstract and discussion. | Same issue pursued |
| [D15.1](cases/D15.md#issue-1-en) | Keeping a design term while limiting causal language | Request the assignment mechanism, unmeasured factors and sentences implying causation from title to discussion. Mark the evidence for each. | Same issue pursued |

### G · Verification, presentation and editorial requirements

10 papers, 14 issues.

| ID | Issue | What to check first | Feedback |
|---|---|---|---|
| [D01.1](cases/D01.md#issue-1-en) | Which panels have public image data? | Match each figure number to an image file, its access permissions and the repository version. | Overall assessment only |
| [D01.4](cases/D01.md#issue-4-en) | Conference abstracts with limited access | List claims supported only by conference abstracts and look for substitute sources or public versions. | Item-specific assessment |
| [D02.4](cases/D02.md#issue-4-en) | What does the black line represent? | Inspect the final Fig. 6b and caption separately for the black line label and baseline model description. | Outcome unknown |
| [D03.2](cases/D03.md#issue-2-en) | Is a pointer to a supplementary table enough? | Compare the original and adjusted results with the corresponding sentence. Can readers see what changed? | Overall assessment only |
| [D05.3](cases/D05.md#issue-3-en) | Can evolving code reproduce a specific estimate? | Locate the corresponding code version and input snapshot, then inspect dependencies and execution paths as needed. | Same issue pursued |
| [D05.4](cases/D05.md#issue-4-en) | Regional coverage without a denominator | Give observed and target region counts, the coverage period and the assumptions needed to extrapolate nationally. | Outcome unknown |
| [D06.3](cases/D06.md#issue-3-en) | Tool source code and benchmarking scripts | Work backward from a comparison figure to the method, control and plotting scripts and their dependencies. | Overall assessment only |
| [D06.4](cases/D06.md#issue-4-en) | Outcomes by panel and the definition of R² | Map old figure numbers to new ones. Check trait type, metric definition and citation in each panel. | Outcome unknown |
| [D07.2](cases/D07.md#issue-2-en) | Why does the baseline table include age 19? | Match age calculation rules and counts to consent, enrollment and randomization. | Overall assessment only |
| [D07.4](cases/D07.md#issue-4-en) | Medication patterns and doses | List counts, dose ranges, units, missing values and supplementary table locations by arm and drug. | Overall assessment only |
| [D09.4](cases/D09.md#issue-4-en) | An optional move to the main figures and renumbering | Check for separate editorial requirements. Match the reply, main figures and Extended Data by content. | Outcome unknown |
| [D11.4](cases/D11.md#issue-4-en) | A firm display limit and a suggested figure move | Compare the letter with the main, supplementary and Extended Data figure lists. Mark counts, items and format constraints separately. | Outcome unknown |
| [D12.4](cases/D12.md#issue-4-en) | Current code and the version actually run | Distinguish the language, version and entry point used for the study from alternatives released later. | Item-specific assessment |
| [D16.4](cases/D16.md#issue-4-en) | Alternative ways to meet reproducibility requests | Request input locations, path configuration, execution order, environment and independent run records for one figure. | Item-specific assessment |

### By paper

| Paper | Journal | Type | Selected issues |
|---|---|---|---|
| [D01 · Ultra-high-field MRI and cross-scanner comparisons](cases/D01.md#english) | Nature Methods | Brief Communication | Which panels have public image data? · Fixed scan parameters or matched contrast? · Imaging sequences missing from the demonstration · Conference abstracts with limited access |
| [D02 · Evaluating image restoration and cell segmentation algorithms](cases/D02.md#english) | Nature Methods | Article | A new question about supervision after adding comparators · Local blur and uneven illumination · How far can a result for one stain generalize? · What does the black line represent? |
| [D03 · Plasma tau staging and cohort validation](cases/D03.md#english) | Nature Aging | Article | One covariate missing from the list · Is a pointer to a supplementary table enough? · A prediction request with limited follow-up · Renal function and different measures |
| [D04 · Optical performance in ocular imaging and a marker of myopia](cases/D04.md#english) | Nature Biomedical Engineering | Article | A fold increase at equal acquisition time · Are the control parameters realistic? · How much motion can be ignored? · Do older hardware limits apply to current methods? |
| [D05 · Modeling global excess mortality and comparing countries](cases/D05.md#english) | Nature | Analysis | Can point estimates support a ranking? · An unusual year in the reference period · Can evolving code reproduce a specific estimate? · Regional coverage without a denominator |
| [D06 · Calibration, width and implementations of polygenic prediction intervals](cases/D06.md#english) | Nature Genetics | Technical Report | The width cost of interval coverage · Comparing two inputs on the same traits · Tool source code and benchmarking scripts · Outcomes by panel and the definition of R² |
| [D07 · A randomized trial with a sham control](cases/D07.md#english) | Nature Medicine | Article | A new control arm after a trial has ended · Why does the baseline table include age 19? · Age adjustment and variation in effects by age · Medication patterns and doses |
| [D08 · Individual-level data from 51 randomized trials and follow-up over time](cases/D08.md#english) | Nature Medicine | Analysis | Whom can censoring weights miss? · Absolute benefit and conditional relative effects · An analogy beyond follow-up · Does sex adjustment answer a stratification question? |
| [D09 · Evaluating a retinal foundation model across datasets](cases/D09.md#english) | Nature | Article | Validation scope varies by task within one model · What comparison can imperfect labels support? · Competing methods within a shared framework · An optional move to the main figures and renumbering |
| [D10 · Comparing polygenic scores across ancestries](cases/D10.md#english) | Nature Genetics | Technical Report | Method constraint or implementation limit? · Average advantage and trait-specific advantage · Did the simulations vary the factor in question? · Population inclusion and independent splits |
| [D11 · Developing and validating a community referral model](cases/D11.md#english) | Nature Medicine | Article | Fewer validation events than expected · Components of the composite endpoint · Can sites act on model predictions? · A firm display limit and a suggested figure move |
| [D12 · Plasma biomarker clocks and time to symptom onset](cases/D12.md#english) | Nature Medicine | Article | Clinical terminology and cohort codes · What happened to people without observed onset? · Number and spacing of repeated measurements · Current code and the version actually run |
| [D13 · Comparing within-sibship and population genetic associations](cases/D13.md#english) | Nature Genetics | Articles | Unbiased relative to which target? · What problem would the requested software solve? · Which quantity changed under a different model? · Do selected phenotypes support broad recommendations? |
| [D14 · Cohort comparisons of proteomic age clocks and a composite measure](cases/D14.md#english) | Nature Aging | Article | Does a smaller P value mean greater precision? · Order of operations for the composite score · Which claim does a likelihood ratio test support? · How the background set changes enrichment |
| [D15 · Matched observational cohorts from different vaccination periods](cases/D15.md#english) | Nature Medicine | Brief Communication | Keeping a design term while limiting causal language · A larger effect may indicate bias · Accepting the sensitivity analysis while disputing a threshold · Death as a competing event or a composite component |
| [D16 · Spatial transcriptomic age prediction and cross-dataset validation](cases/D16.md#english) | Nature | Article | Age groups and individual predictions · Check the worksheet when intervals and colors disagree · Separate cross-validation and a shared test set · Alternative ways to meet reproducibility requests |

## 中文

[回到知识库](README.md#中文) · [多轮追问对照](followups.md#中文)

按受影响的主要判断分组。点击编号查看原始定位、当次答复、后续记录与适用边界。一项争议只计一个主题，同一论文可出现在多个主题下。

### A · 测量、标签与终点定义

8 篇论文，8 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D02.2](cases/D02.md#issue-2) | 局部模糊和照明不均 | 分别找出真实整图、局部模拟、未受损区域评价和照明校正说明。 | 另一人提出相关问题 |
| [D03.4](cases/D03.md#issue-4) | 肾功能与不同指标 | 逐项查看分层样本量、浓度和比值结果，确认分层阈值。 | 仅整轮评价 |
| [D04.3](cases/D04.md#issue-3) | 能忽略多大幅度的运动 | 索取运动量级、采集间隔和配准假设，查找主张中是否有量级上限。 | 后续未知 |
| [D09.2](cases/D09.md#issue-2) | 不完美标签能支持何种比较 | 收集每套数据的标注流程、人数、争议处理及独立参照，确认比较目标。 | 后续未知 |
| [D11.2](cases/D11.md#issue-2) | 复合终点由什么构成 | 查定义、计数对象、不同支持方式能否重叠，以及是否另有分结局的模型结果。 | 仅整轮评价 |
| [D12.1](cases/D12.md#issue-1) | 临床术语与队列编码 | 先查两队列的诊断字段和事件判定规则，标记现有记录无法区分的类型。 | 同一争议继续追问 |
| [D14.2](cases/D14.md#issue-2) | 组合分数的计算次序 | 请给逐步公式、单位、每个成分的离散程度和最终用于模型的分数。 | 同一争议继续追问 |
| [D15.4](cases/D15.md#issue-4) | 死亡作为竞争事件还是复合终点 | 找出死亡在主要分析和补充分析中的处理规则、记录覆盖和各自估计目标。 | 后续未知 |

### B · 对照选择与比较公平性

10 篇论文，11 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D01.2](cases/D01.md#issue-2) | 固定扫描参数还是匹配对比度 | 先要各组采集参数、参与者对应关系和图注原句，圈出为实现目标而改变的参数。 | 仅整轮评价 |
| [D02.1](cases/D02.md#issue-1) | 增加对照后又被质疑监督信息 | 把每种工具能用的图像、标签和训练方式列成表，同时明确论文要比较工具实用性还是算法。 | 同一人转向相关问题 |
| [D04.1](cases/D04.md#issue-1) | 相同采集时间下的倍数主张 | 请作者给出等时采集下信号、噪声和平均次数的计算，追溯倍数来自哪一步。 | 同一争议继续追问 |
| [D04.2](cases/D04.md#issue-2) | 对照参数是否现实 | 核对抖动参数来源、设备配置、可达到的最佳条件及对应模拟设置。 | 同一争议继续追问 |
| [D06.2](cases/D06.md#issue-2) | 同一批性状比较两种输入 | 找出两种输入同时可得的性状和队列，按结局类型成对比较。 | 仅整轮评价 |
| [D07.1](cases/D07.md#issue-1) | 已结束试验无法再加对照 | 请提供预设组别、实际刺激条件、盲法检查及讨论中解释对照的原句。 | 仅整轮评价 |
| [D09.3](cases/D09.md#issue-3) | 新增同框架的竞争方法 | 列出已比较策略及共享的训练资料、框架和评估任务，确认缺少哪些强基线。 | 直接评价该项 |
| [D10.1](cases/D10.md#issue-1) | 方法约束还是实现限制 | 核对软件版本、可用变异集合与实际保留数，确认能否在共同位点上复核。 | 仅整轮评价 |
| [D13.2](cases/D13.md#issue-2) | 指定软件想解决什么问题 | 区分同胞内和家庭间相关，查实际实现、标准误和排除亲属前后的比较。 | 仅整轮评价 |
| [D14.4](cases/D14.md#issue-4) | 背景集合改变富集解释 | 请先给出分析方法中的背景集合，以及实际能测到并进入分析的项目清单。 | 同一争议继续追问 |
| [D16.3](cases/D16.md#issue-3) | 各自交叉验证与共同测试集 | 请给两法的训练与验证来源，以及共同特征和重叠细胞类型清单。 | 同一争议继续追问 |

### C · 统计量与不确定性

10 篇论文，13 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D05.1](cases/D05.md#issue-1) | 点估计能否用于排名 | 先看排名所用指标、各估计区间及名次随不确定性变化的示例。 | 直接评价该项 |
| [D06.1](cases/D06.md#issue-1) | 区间覆盖背后的宽度代价 | 并列整理训练规模、实际覆盖率、区间平均宽度与参照方法的结果。 | 仅整轮评价 |
| [D07.3](cases/D07.md#issue-3) | 调整年龄与年龄异质性 | 先查模型里的年龄编码和年龄项估计。若还要判断治疗效果是否随年龄变化，再找交互项与预设亚组。 | 仅整轮评价 |
| [D08.2](cases/D08.md#issue-2) | 绝对获益与条件相对效应 | 分别标记各指标的起点、时间窗、分母和尺度，确认是否都从原随机组计算。 | 直接评价该项 |
| [D08.4](cases/D08.md#issue-4) | 调整性别能否回答分层问题 | 对照原模型、分层估计及区间，查明是否还声称组间差异或无差异。 | 仅整轮评价 |
| [D10.2](cases/D10.md#issue-2) | 平均优势和逐性状优势 | 请给分人群、性状、队列的配对结果及直接差异区间，并标明汇总方法。 | 直接评价该项 |
| [D10.3](cases/D10.md#issue-3) | 模拟是否改变了被质疑的因素 | 请提供解释性能差异的原句，以及模拟设置中涉及样本量的几行，标明还变动了哪些条件。 | 同一争议继续追问 |
| [D11.1](cases/D11.md#issue-1) | 验证事件数低于预期 | 将设计和实际的开发、验证事件数分别列出，再核对关键阈值的区间。 | 直接评价该项 |
| [D12.3](cases/D12.md#issue-3) | 重复测量的数量与间隔 | 请给每人测量次数分布、相邻间隔与总时长，注明各队列最低入选条件。 | 后续未知 |
| [D13.3](cases/D13.md#issue-3) | 替代模型改变了哪个量 | 把两种模型的原始估计、相对衰减和不确定性分开核对。 | 仅整轮评价 |
| [D14.1](cases/D14.md#issue-1) | 较小的 P 值能否说明估计更精确 | 并列点估计和区间，查有无同样本上的直接差值比较，寻找摘要里的排序词。 | 仅整轮评价 |
| [D14.3](cases/D14.md#issue-3) | 似然比检验能支持哪句话 | 核对两个比较模型、检验对象、区间来源及图文数值，确认是否估计了 C 指数差值。 | 仅整轮评价 |
| [D16.2](cases/D16.md#issue-2) | 区间与颜色不一致时先查工作表 | 请把相应图和所用数值表放在一起，对照数据集、行标签、区间和用色规则。 | 同一争议继续追问 |

### D · 外部验证与适用范围

5 篇论文，5 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D02.3](cases/D02.md#issue-3) | 特定染色能支持多宽的外推 | 请提供按成像方式和染色分组的训练、验证样本及分项表现。 | 仅整轮评价 |
| [D09.1](cases/D09.md#issue-1) | 同一模型不同任务的验证范围 | 为每个任务单列训练地、验证地与是否独立，逐条核对结果段的泛化描述。 | 仅整轮评价 |
| [D10.4](cases/D10.md#issue-4) | 纳入人群与独立拆分 | 先查目标人群可用人数，画出发现、调参和测试样本来源及可能重叠。 | 仅整轮评价 |
| [D11.3](cases/D11.md#issue-3) | 部署场景是否支持行动 | 索取各机构可用设备、供给条件、人员训练及识别风险后的实际路径。 | 仅整轮评价 |
| [D16.1](cases/D16.md#issue-1) | 年龄分组与个体预测 | 列出外部数据中真实年龄的取值数、每组样本、个体预测值和误差，按细胞类型核对。 | 同一争议继续追问 |

### E · 混杂、选择与因果解释

5 篇论文，6 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D03.1](cases/D03.md#issue-1) | 协变量清单漏掉一项 | 拿到每个结局的模型公式和样本数，逐项核对年龄、性别、教育及分型是否可用。 | 同一争议继续追问 |
| [D05.2](cases/D05.md#issue-2) | 异常年份影响参照基线 | 确认历史序列长度和异常季节如何进入基线，有无替代时间窗。 | 仅整轮评价 |
| [D08.1](cases/D08.md#issue-1) | 删失加权未覆盖哪些人 | 查每段风险集、权重模型变量及缺失的时变信息，把时间趋势与人群变化分开。 | 直接评价该项 |
| [D12.2](cases/D12.md#issue-2) | 未观察到发病的人去了哪里 | 逐一列出入组前已发病、死亡、失访与未发病者如何处理，以及每项敏感性分析覆盖谁。 | 同一争议继续追问 |
| [D15.2](cases/D15.md#issue-2) | 更大的效应也可能提示偏倚 | 并排列出各组为何接种、如何匹配、保留了哪些人、基线风险及可能的选择路径。 | 后续未知 |
| [D15.3](cases/D15.md#issue-3) | 接受敏感性分析，保留阈值异议 | 先确认效应指标、换算假设、估计值及区间，询问阈值依据和合理混杂强度。 | 后续未知 |

### F · 主张边界与措辞

6 篇论文，7 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D01.3](cases/D01.md#issue-3) | 未展示的成像序列 | 核对是否真的采集过其他序列、失败在哪里，以及审稿人允许的替代方式。 | 仅整轮评价 |
| [D03.3](cases/D03.md#issue-3) | 随访不足的预测请求 | 先查采血与访视的时间线、采血后事件数及可随访时长。 | 同一争议继续追问 |
| [D04.4](cases/D04.md#issue-4) | 旧设备限制能否代表当前方法 | 找出描述竞争方案限制的原句，核对其依赖的硬件条件与引用年代。 | 仅整轮评价 |
| [D08.3](cases/D08.md#issue-3) | 随访外的类比 | 要求提供随访分布、各时间点剩余人数和使用长期类比的原句。 | 仅整轮评价 |
| [D13.1](cases/D13.md#issue-1) | 无偏相对于什么目标 | 请先定义目标量、统计估计量和连接二者的假设，找出可能仍存在的家庭内影响。 | 仅整轮评价 |
| [D13.4](cases/D13.md#issue-4) | 有限表型能支持普遍建议吗 | 请列研究表型构成、影响明显和不明显的例子，并找出摘要和讨论中的范围词。 | 同一争议继续追问 |
| [D15.1](cases/D15.md#issue-1) | 保留设计术语时如何限制因果措辞 | 索取分配机制、未测因素及标题到讨论中暗示因果的原句，标记每一处依据。 | 同一争议继续追问 |

### G · 可复核性、呈现与编辑要求

10 篇论文，14 条争议。

| 编号 | 争议 | 先核对的材料 | 后续证据 |
|---|---|---|---|
| [D01.1](cases/D01.md#issue-1) | 公开图像对应哪些图版 | 把图号、图像文件名、访问权限和仓库版本逐项对上。 | 仅整轮评价 |
| [D01.4](cases/D01.md#issue-4) | 难以获得的会议摘要 | 列出哪些判断仅依赖会议摘要，有无可替换来源或可公开版本。 | 直接评价该项 |
| [D02.4](cases/D02.md#issue-4) | 图中黑线代表什么 | 打开最终图 6b 和图注，分别找黑线标记与基线模型说明。 | 后续未知 |
| [D03.2](cases/D03.md#issue-2) | 只指向补表是否足够 | 把原结果、调整后结果与正文对应句放在一起，检查读者能否看出变化。 | 仅整轮评价 |
| [D05.3](cases/D05.md#issue-3) | 动态代码能否重建当次结果 | 先找本次结果对应的代码版本和输入快照，再按需要核对依赖及执行路径。 | 同一争议继续追问 |
| [D05.4](cases/D05.md#issue-4) | 区域覆盖缺分母 | 先给出观测和目标地区数量、覆盖时段及从局部推及全国所需假设。 | 后续未知 |
| [D06.3](cases/D06.md#issue-3) | 工具源码与论文比较脚本 | 从一张比较图反查本方法、对照及生成图的各段脚本与依赖。 | 仅整轮评价 |
| [D06.4](cases/D06.md#issue-4) | 分图结局与 R² 定义 | 确认旧图和新图编号，按分图逐一核对性状类型、指标定义与引用。 | 后续未知 |
| [D07.2](cases/D07.md#issue-2) | 为何基线表出现 19 岁 | 把同意、纳入和随机化三个时间点与年龄计算规则、人数逐项匹配。 | 仅整轮评价 |
| [D07.4](cases/D07.md#issue-4) | 用药构成和剂量 | 按随机组和药物列人数、剂量范围、单位、缺失及补表位置。 | 仅整轮评价 |
| [D09.4](cases/D09.md#issue-4) | 可选主图调整与图号重排 | 查明编辑是否另有强制要求，并按图内容对照回复版、主文和扩展图。 | 后续未知 |
| [D11.4](cases/D11.md#issue-4) | 硬性展示限制与建议移图 | 对照来信原句与现有主图、补图和扩展图清单，分别标记数量、移图对象和版式限制。 | 后续未知 |
| [D12.4](cases/D12.md#issue-4) | 最新代码与实际运行版本 | 区分发表时运行的语言、版本、入口及后来公开的替代实现。 | 直接评价该项 |
| [D16.4](cases/D16.md#issue-4) | 能否用其他方式满足复现要求 | 请给一张图的输入位置、路径配置、执行顺序、环境及独立运行记录。 | 直接评价该项 |

### 按论文查找

| 论文 | 期刊 | 类型 | 选取的争议 |
|---|---|---|---|
| [D01 · 超高场 MRI 的成像展示与跨设备比较](cases/D01.md#中文) | Nature Methods | Brief Communication | 公开图像对应哪些图版、固定扫描参数还是匹配对比度、未展示的成像序列、难以获得的会议摘要 |
| [D02 · 图像修复和细胞分割算法评估](cases/D02.md#中文) | Nature Methods | Article | 增加对照后又被质疑监督信息、局部模糊和照明不均、特定染色能支持多宽的外推、图中黑线代表什么 |
| [D03 · 血浆 tau 分期与队列验证](cases/D03.md#中文) | Nature Aging | Article | 协变量清单漏掉一项、只指向补表是否足够、随访不足的预测请求、肾功能与不同指标 |
| [D04 · 眼部成像的物理性能及近视标志物研究](cases/D04.md#中文) | Nature Biomedical Engineering | Article | 相同采集时间下的倍数主张、对照参数是否现实、能忽略多大幅度的运动、旧设备限制能否代表当前方法 |
| [D05 · 全球超额死亡的模型估计与跨国比较](cases/D05.md#中文) | Nature | Analysis | 点估计能否用于排名、异常年份影响参照基线、动态代码能否重建当次结果、区域覆盖缺分母 |
| [D06 · 多基因预测区间的校准、宽度与实现比较](cases/D06.md#中文) | Nature Genetics | Technical Report | 区间覆盖背后的宽度代价、同一批性状比较两种输入、工具源码与论文比较脚本、分图结局与 R² 定义 |
| [D07 · 假刺激对照随机试验](cases/D07.md#中文) | Nature Medicine | Article | 已结束试验无法再加对照、为何基线表出现 19 岁、调整年龄与年龄异质性、用药构成和剂量 |
| [D08 · 51 项随机试验的个体数据汇总与随访时间分析](cases/D08.md#中文) | Nature Medicine | Analysis | 删失加权未覆盖哪些人、绝对获益与条件相对效应、随访外的类比、调整性别能否回答分层问题 |
| [D09 · 眼底影像基础模型的跨数据集评估](cases/D09.md#中文) | Nature | Article | 同一模型不同任务的验证范围、不完美标签能支持何种比较、新增同框架的竞争方法、可选主图调整与图号重排 |
| [D10 · 跨祖源多基因评分方法比较](cases/D10.md#中文) | Nature Genetics | Technical Report | 方法约束还是实现限制、平均优势和逐性状优势、模拟是否改变了被质疑的因素、纳入人群与独立拆分 |
| [D11 · 社区转诊预测模型的开发与验证](cases/D11.md#中文) | Nature Medicine | Article | 验证事件数低于预期、复合终点由什么构成、部署场景是否支持行动、硬性展示限制与建议移图 |
| [D12 · 血浆标志物时间模型及症状出现时间](cases/D12.md#中文) | Nature Medicine | Article | 临床术语与队列编码、未观察到发病的人去了哪里、重复测量的数量与间隔、最新代码与实际运行版本 |
| [D13 · 同胞内与群体遗传关联估计的比较](cases/D13.md#中文) | Nature Genetics | Articles | 无偏相对于什么目标、指定软件想解决什么问题、替代模型改变了哪个量、有限表型能支持普遍建议吗 |
| [D14 · 多种蛋白质年龄时钟及组合指标的队列比较](cases/D14.md#中文) | Nature Aging | Article | 较小的 P 值能否说明估计更精确、组合分数的计算次序、似然比检验能支持哪句话、背景集合改变富集解释 |
| [D15 · 不同接种时期的匹配观察性队列比较](cases/D15.md#中文) | Nature Medicine | Brief Communication | 保留设计术语时如何限制因果措辞、更大的效应也可能提示偏倚、接受敏感性分析，保留阈值异议、死亡作为竞争事件还是复合终点 |
| [D16 · 空间转录组年龄预测与跨数据集验证](cases/D16.md#中文) | Nature | Article | 年龄分组与个体预测、区间与颜色不一致时先查工作表、各自交叉验证与共同测试集、能否用其他方式满足复现要求 |
