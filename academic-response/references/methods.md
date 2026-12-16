# Does the reviewer’s method answer the question? / 审稿人提出的方法能回答原问题吗

[English](#english) · [中文](#中文)

## English

Give a decision on the proposed method and a separate decision on the manuscript claim. A reviewer can identify a real flaw and propose a remedy that leaves it in place. Rejecting that remedy still leaves the author responsible for the flaw. Lead with the least work that resolves this issue. When the author wants a letter, turn the decisive comparison and its limitation into usable wording. Keep internal planning out of the letter.

### Compare the two analyses on the same question

- **Reconstruct the intended comparison.** In plain language, who or what would count, from which starting point, under which two conditions, and what difference matters? Check the original plan, the assignment or sampling log and the code actually used where they disagree. State what each analysis would measure if it worked perfectly. Point out any change in population, exposure, time window, weighting, reference or outcome.
- **Give the objection its strongest test.** Name a plausible process that could produce the reported result even if the explanation were wrong. Would it also produce the proposed check’s reassuring result? If so, explain which uncertainty survives. A new estimator may change precision while leaving the comparison biased. Two analyses using the same selected records can agree for the same wrong reason.
- **State what would change your mind.** Find one contrast, record or design feature that separates the explanations. If several changes coincide, compare like with like at an intermediate step. Label what is held fixed. A decomposition can depend on the order of changes. Where nothing varies independently, extra adjustment alone cannot supply the missing comparison.

### Look where a decision can reverse

| Source of disagreement | What to check before changing the analysis |
|---|---|
| A covariate is missing | Trace its value to the event that generated it. A field updated after assignment may encode part of the effect being studied. A late data entry can also record an earlier state. For a total effect, justify the adjustment set and check for actual alternatives within relevant strata. Empty cells can force extrapolation. See [adjustment](https://pmc.ncbi.nlm.nih.gov/articles/PMC2744485/) and [support](https://pmc.ncbi.nlm.nih.gov/articles/PMC4107929/). |
| The conclusion changes after a different analysis | Separate the quantity being averaged from the uncertainty calculation. Who gets equal influence? Would the same records have entered either analysis? Check where the sign changes before attributing it to software. See [target and weighting](https://discovery.ucl.ac.uk/id/eprint/10152306/) and D13.3. |
| A different test is requested | Reconstruct the null, units that could actually move, constraints and probabilities. An exact randomization test follows the assignment mechanism. Counting outcomes equally requires equally likely assignments. For several tests, establish what counts as a discovery. One claim requiring every component to pass differs from several opportunities to declare a success. See [randomization](https://pmc.ncbi.nlm.nih.gov/articles/PMC9007899/) and [multiple endpoints](https://www.fda.gov/media/162416/download#page=12). |
| A control is supposed to settle bias | Explain why the control should share the bias and escape the effect. A null control can miss the bias. An unexpected signal can have its own cause. Subtract it only with a justified relationship between the two errors. See [negative controls](https://pubmed.ncbi.nlm.nih.gov/37338976/). |

Use these sources for method reasoning. Apply the actual study plan and editorial correspondence. When computing a limit, preserve constraints shared across records. Combine the terms for a common unknown before taking extremes. Show whether the limiting case is feasible. Distinguish a guaranteed range from a confidence interval.

### Does equality change the answer?

First identify the decision the threshold controls. A display cutoff can legitimately differ from an eligibility rule. For two accounts of the same decision, write each as a condition for **keeping** a record. Check the units, precision, scale and timing, including any rounding before comparison. Verify which rule ran using the relevant analysis record.

For an exact decimal scale, the optional [threshold checker](../scripts/threshold_check.py) compares the written and applied rules over the whole scale. In the skill directory run `python3 scripts/threshold_check.py`, paste one JSON object on standard input and end input. This fictional example uses aggregated counts only.

```json
{"comparable":true,"reported":["<","3.2"],"applied":["<=","3.2"],"counts":[["3.1",5],["3.20",2],["3.3",1]]}
```

Here the stated rule would include five observations. The rule used includes those five and two at the boundary. A partial reply could say “The analysis included the two observations at 3.2. The Methods described a strict cutoff, which would have excluded them.” Verify the planned rule and downstream results before saying which correction is needed or whether the conclusion stands.

- Set `comparable` to true only for the same question and exact scale. Use `<`, `<=`, `>` or `>=` and a decimal string. Do not infer ties from a rounded table. If precision, missingness, transformations or joint criteria matter, check the actual analysis first.
- Omit `counts` if exact observations are unavailable. Otherwise give up to 1,000 distinct decimal strings with positive integer frequencies. Use only authorized, nonidentifying aggregates. Input is limited to 100,000 characters. The tool reads no files and prints no input values.
- `same_definition` compares the rules. `observed` is unknown without counts. Otherwise `reported_only` and `applied_only` show how many supplied records change in each direction. Equal totals may hide different membership. The tool cannot verify a run, completeness, approval or effect on the conclusion.

### Decide and reply

- **Adopt or correct.** If the suggested analysis answers the intended question and repairs a real defect, explain the error and fix the affected estimate, uncertainty or language. A prespecified error still needs correction. Distinguish the original plan, the deviation, why it occurred and which results changed.
- **Defend or supplement.** If the original comparison is valid for the retained claim, explain why. State the different question an alternative answers. Report relevant conflicting evidence. See [cases D13.2 and D14.4](sources.md) on the limits of substitutes. When work is still required by an editor, supply it if valid and feasible or seek a decision on a clearly defined substitute.
- **Leave open or narrow.** If neither approach separates the explanations, name the missing evidence. Offer a specific defensible sentence and say which contribution it gives up. Do not recast an assumption as a finding or an exploratory result as planned.

For example, a randomized invitation to a workshop includes a handbook. The reviewer wants a comparison of attendees and nonattendees. Attendance may reflect motivation. The authors can defend the effect of the invitation package if the assigned groups were compared appropriately. They cannot isolate attendance by treating the invitation as an instrument if the handbook itself can affect the outcome. [Instrumental variables and the affected population](https://www.nber.org/papers/t0118)

### Optional calculation for a finite archive

If a few possible records remain, stop as soon as all compatible records imply the same action. When finding an efficient sequence is difficult, use [the archive planner](../scripts/audit_plan.py) from the skill folder with `python3 scripts/audit_plan.py checks.json`. For up to 64 states and 12 checks, use anonymous text labels and nonnegative integer costs in one unit. Within a column use only integers or only text. Each row is a possible state with an independently justified action and a definite reading for every check. The rows must exhaust the possibilities. Costs are fixed and additive. Example input follows.

```json
{"costs":{"sheet":3,"note":1},"states":[
  {"id":"a","action":"keep","readings":{"sheet":"old","note":"X"}},
  {"id":"b","action":"keep","readings":{"sheet":"new","note":"X"}},
  {"id":"c","action":"correct","readings":{"sheet":"new","note":"Y"}}]}
```

The note alone determines the action here. The planner minimizes worst-case total cost. Use `--budget 5` to test a limit of five units. Read `best_first` for ties and follow the branch of `tree` matching the actual reading. Stop if an unexpected reading contradicts the state list. It can return a pair that no listed check separates. It cannot verify that the possibilities are complete, choose the right action for a state or assign probabilities. Exclude mandatory deliveries from optional savings. For noisy measurements, unlisted explanations or uncertain costs, explain the uncertainty instead of promising an optimum.

## 中文

分别回答“建议的方法是否值得用”和“论文原句能否保留”。审稿人可能指出了真实缺陷，提出的改法却没有消除它。拒绝这项改法后，作者仍须处理原缺陷。 先说解决这条意见最少要做什么。作者要信稿时，把决定性的比较和局限写成能直接使用的文字，内部安排留在信外。

### 让两种分析回答同一个问题

- **还原研究要做的比较。** 用日常语言说清哪些对象算在内、从何时开始、在哪两种条件下比较、关心哪种差异。原方案、分配或抽样记录、实际运行代码若有冲突，先核实。即使两种分析都执行无误，各自测量的是什么？指出人群、暴露、时间窗、权重、参照或结局有没有变化。
- **认真检验对方的担心。** 找一个即使论文解释错误，也能产生观察结果的具体过程。假如它成立，建议的新核查仍可能得出令人放心的结果吗？若能，说明还排除不了什么。换一种估计方法可能只改变精度，比较中的偏倚仍在。两项分析若只用同一批被筛选过的记录，也可能因为同一处偏差而一致。
- **说清什么会让你改变判断。** 找能分开两种解释的一组对照、一项记录或一个设计条件。几项因素同时变化时，先补一个口径可比的中间结果，写明哪些条件保持不变。拆分变化的结果可能依赖拆分顺序。若两个因素始终同步变化，单靠追加调整无法补出缺失的对照。

### 优先核对可能改变决定的地方

| 争议来自哪里 | 改分析前核对什么 |
|---|---|
| 漏调了一个变量 | 追到产生该数值的事件。分配后更新的字段可能记录了效果产生的环节。晚录入的值也可能反映较早的状态。若目标是总效应，说明选取调整变量的理由，核对相关分层内是否真的存在可比条件。空缺组合可能迫使模型外推。参见[调整变量](https://pmc.ncbi.nlm.nih.gov/articles/PMC2744485/)和[可比范围](https://pmc.ncbi.nlm.nih.gov/articles/PMC4107929/)。 |
| 换分析后方向变了 | 分开核对平均的对象和不确定性的算法。哪些单位获得相同权重？两种分析纳入的是同一批记录吗？先找出变号发生在哪一步，再判断能否归因于软件。参见[目标与权重](https://discovery.ucl.ac.uk/id/eprint/10152306/)和 D13.3。 |
| 要求换检验 | 还原零假设、真实可交换的单位、限制条件和概率。精确随机化检验遵循实际分配机制。按分配方案个数等权计算，前提是每个方案等可能。涉及多个检验时，先问怎样才算成功。一个结论要求全部条件都成立，与多个指标分别有机会宣布成功，承担的错误风险不同。参见[随机分配](https://pmc.ncbi.nlm.nih.gov/articles/PMC9007899/)和[多终点](https://www.fda.gov/media/162416/download#page=12)。 |
| 认为加个对照就能排除偏倚 | 说明对照为什么会受到同一种偏倚，又为什么不会受到目标效应的影响。对照无明显信号可能漏掉偏倚。有信号也可能来自其他原因。只有两边的误差关系有依据，才可直接扣除。参见[阴性对照](https://pubmed.ncbi.nlm.nih.gov/37338976/)。 |

这些资料帮助判断方法是否适用。具体要求以本研究方案和编辑来信为准。计算界限时，保留各条记录共同受到的限制。先合并同一未知量的贡献，再求极端情形。说明边界能否实际达到，区分确定界限与置信区间。

### 恰好等于界限时怎么处理

先说清阈值用来决定什么。突出显示的界限可以与正式纳入标准不同。若是同一决定的两种说法，先把两条都写成**保留记录**的条件，核对单位、精度、标尺和时点，尤其留意比较前是否舍入。凭相应分析记录查清实际使用了哪一条。

若可使用精确十进制值，可选用[阈值核对工具](../scripts/threshold_check.py)在整个标尺上对照文字规则与执行规则。进入技能目录运行 `python3 scripts/threshold_check.py`，在标准输入中粘贴一个 JSON 对象后结束输入。下面用虚构的汇总频数示范。

```json
{"comparable":true,"reported":["<","3.2"],"applied":["<=","3.2"],"counts":[["3.1",5],["3.20",2],["3.3",1]]}
```

按所写规则应纳入五条，实际规则还会纳入两条等于界限的记录。部分回复可以写成“分析纳入了两条数值为 3.2 的记录。方法段写的是严格小于，按该表述这两条会被排除。”还要核实原方案及对后续结果的影响，才能说应该改哪一处、结论是否保留。

- 只有问题和精确标尺都一致时才设 `comparable` 为真。运算符取 `<`、`<=`、`>` 或 `>=`，数值用十进制字符串。不能从舍入表推定等值。若精度、缺失、变换或联合条件会影响分类，先查实际分析。
- 没有精确观测时省略 `counts`。有记录时最多输入 1,000 个不同的十进制数值字符串及其正整数频数，只用获准的无身份信息汇总。总输入不超过 100,000 字符。工具不读取文件，也不打印输入数值。
- `same_definition` 表示两条规则定义是否相同。没有频数时 `observed` 为未知。有频数时，`reported_only` 与 `applied_only` 分别给出所填记录中只有文字规则、只有执行规则会纳入的数量。总数相同也可能换了人。工具无法证明实际执行、记录完整性、批准状态或结论影响。

### 作出决定并回复

- **采纳或纠正。** 建议的方法确实回答原问题并能修补缺陷，就说明错误，改正受影响的估计、不确定性或文字。预设方案中的错误也要纠正。分别说明原计划、实际偏离、原因和受影响的结果。
- **坚持或补充。** 原比较足以支持保留的主张时，给出依据。说明替代分析回答的另一个问题。如实报告相关的相反证据。替代方案能解决多大范围的问题，见[案例 D13.2、D14.4](sources.md)。若编辑仍有明确要求，可行且有效就落实，否则提出明确替代并请编辑决定。
- **保留待定或收窄。** 两种做法都分不开关键解释时，指出缺少的证据。给出可辩护的替换句，并说明这样会放弃哪项贡献。不能把假设写成发现，也不能把探索性结果说成预设。

例如，随机发出的工作坊邀请还附带一本手册。审稿人要求比较出席者与未出席者，但出席可能受个人动机影响。若按原分配进行了适当比较，作者可以为整套邀请措施的效果辩护。若手册本身就能影响结局，把邀请当作工具变量也无法据此单独识别出席的效果。参见[工具变量和效应适用人群](https://www.nber.org/papers/t0118)。

### 可选计算 · 只剩有限个档案版本

剩下的所有可能版本都支持同一行动时，就可以停。核查顺序难选时，可在技能目录运行 `python3 scripts/audit_plan.py checks.json`，使用[档案核查工具](../scripts/audit_plan.py)。最多 64 个版本、12 项核查。用匿名文字代号，成本以同一单位的非负整数表示。每列读数统一用整数或文字。每行是一个可能版本，填入另有依据的处置决定和各项核查确定会读到的值。版本必须列尽，成本须固定且可相加。以下是示例输入。

```json
{"costs":{"sheet":3,"note":1},"states":[
  {"id":"a","action":"keep","readings":{"sheet":"old","note":"X"}},
  {"id":"b","action":"keep","readings":{"sheet":"new","note":"X"}},
  {"id":"c","action":"correct","readings":{"sheet":"new","note":"Y"}}]}
```

例中只查备注就能决定。工具寻找最坏情况下总成本最低的方案。用 `--budget 5` 检查 5 个单位预算是否足够。查看 `best_first` 中并列的首选项，按实际读数沿 `tree` 走下一步。若出现清单外的读数，暂停并核对原假设。它也能指出哪两个版本用现有核查都分不开。它无法验证列表是否完整、替作者决定每种情况该怎么处理或给出概率。明确要求交付的项目不能算作可省的工作。读数有噪声、仍有未列明的解释或成本不确定时，说明这些限制，不承诺最优。
