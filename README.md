# Academic Response Skill / 回复学术审稿意见skill

[English](#english) · [中文](#中文)

## English

Get help revising a manuscript after peer review. Start with the editor’s and reviewers’ questions, then identify the evidence that would change your revision plan. Once you confirm what you actually did, the skill can draft a point-by-point reply in English and check it against your manuscript.

**This branch builds on the v0.3 development candidate.** Both raters gave full credit on 5 of 8 real follow-up predictions for v0.3 and 2 of 8 for v0.2. Both versions averaged 9.625/10 across eight simulated consultations. Both earlier versions remain available for comparison. [Results and limitations](docs/validation.md#english)

[Skill guide](academic-response/SKILL.md#english) · [Case library](knowledge/README.md#english) · [Contributing and checks](CONTRIBUTING.md#english) · [Contributors](#contributors) · [v0.2 validation build](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation)

### Start with one comment

> Reviewer 2 asks whether the estimates differ between subgroups. I have each group’s estimate and confidence interval, but I don’t have the result of a test comparing the groups. What can I say now?

Check that the groups share an outcome and time window. Then look for the between-group difference, interaction term or corresponding model output. If you can verify only the group estimates, report them and explain what they establish. A missing test result does not justify writing “We did not perform a test.”

For help interpreting a comment, paste a de-identified letter. For a draft reply, include the relevant manuscript sentence, results, completed revisions and open questions. Check the numbers, figure and table references, revision locations and key facts before sending.

### Three replies to the same question

In this fictional example the reviewer asks about a difference between groups. The next step depends on what the author can verify.

| What the author has verified | How to respond |
|---|---|
| Only a subgroup table is available. The comparison result has yet to be located. | Look for an interaction or direct contrast in the same model. Explain why separate estimates cannot answer the question. Leave the test status open. |
| The author confirms there was no direct comparison, has removed the claim of an advantage from the abstract, and the editor allows a descriptive account. | “We did not directly compare the groups. We have removed the claim of a between-group advantage from the abstract.” Check the main text for any remaining comparative language. |
| The author ran a direct comparison but has yet to report it in the manuscript. | Check the direction, scale and interval. Say that the analysis was done. Cite a location once the result appears in the manuscript. If the editor explicitly requires the comparison, explain any outstanding reporting even if the claim has been removed. |

A subgroup table alone may prompt a request for the direct comparison in the next round. If the reviewer only requested removal of an unsupported claim and the author has revised the relevant passages, check the revision before adding analyses. See the [follow-up guide](academic-response/references/followups.md#english).

### Use locally

The Chinese display name is **回复学术审稿意见skill**. Use `academic-response` as the skill identifier in both languages.

Copy the entire `academic-response/` directory into the skills directory of a tool that supports `SKILL.md`. Keep `agents/` and `references/` in place. To read an example first, open the [point-by-point reply guide](academic-response/references/reply.md#english).

Run the following commands from the repository root to check the project and build a ZIP of the runtime files. Routine checks use Git and the Python 3 standard library. They require no papers, API keys or model calls.

```sh
python3 -B scripts/check_repo.py
python3 -B scripts/build_skill.py --zip dist/academic-response-v0.3-dev.zip
```

The builder packages only the 12 skill files. Choose a new filename if an existing ZIP has different contents. The bilingual build changes the runtime text. The reported scores and hashes refer to the original frozen builds. The bilingual build has yet to undergo the same evaluation.

### Development resources

| Resource | What you can find |
|---|---|
| [Seven topics and source guide](academic-response/SKILL.md#english) | Choose a reference on measurement, controls, statistics, scope, bias, claims or verification. |
| [64 issues](knowledge/index.md#english) | Reviewer concerns, evidence gaps and reasons for replies from 16 development papers. |
| [15 follow-ups](knowledge/followups.md#english) | What the same reviewer still wanted to know in the next round. |
| [Nine scenarios](knowledge/strategies.md#english) | When to add evidence, narrow a claim, explain a limitation or maintain a disagreement. |
| [Maintenance](knowledge/maintenance.md#english) | Generate case pages from structured records and trace evidence to public documents and pages. |

PDFs, candidate lists, independent evaluation questions, raw answers, scoring maps and migration materials stay local. The repository contains development summaries, short search fragments, sources and aggregate validation results. Check the terms for each item before making it public or redistributing it.

### Contributors

- **[peiyanggao](https://github.com/peiyanggao)** created and maintains the skill.
- **[GPT (OpenAI Codex)](https://github.com/codex)** helped write the bilingual documentation, update the code and run validation checks.

## 中文

给准备修回论文的作者。先读清审稿人和编辑在问什么，再判断哪条证据会改变修订方案。作者确认实际完成的工作后，技能可以起草英文逐点回复，核对回信和稿件是否一致。

**当前双语分支基于 v0.3 开发候选版。** 在 8 个真实复审案例中，v0.3 有 5 题获两评满分，v0.2 有 2 题。另 8 个模拟修回咨询，两版均为 9.625/10。保留两个旧版对照。[查看验证结果与局限](docs/validation.md#中文)

[技能入口](academic-response/SKILL.md#中文) · [案例知识库](knowledge/README.md#中文) · [开发与检查](CONTRIBUTING.md#中文) · [贡献者](#贡献者) · [v0.2 验证版](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation)

### 从一条意见开始

> 审稿人 2 问两个亚组的估计值是否有差异。我有两组各自的估计值和置信区间，手头没有组间差异的检验结果。现在可以怎么回？

先查两组是否使用同一结局和时间窗，再找组间差值、交互项或对应的分析输出。若暂时只能核实各组估计，可以描述它们，说明这些信息能支持的判断范围。没有拿到检验结果，不能代作者写成“我们没有做过检验”。

只需解释意见时，可以直接贴脱敏后的来信。需要回信时，再补充原稿关键句、相应结果、已经完成的改动和仍待确认的事项。作者在发信前应逐条复核数字、图表编号、修改位置和关键事实。

### 同一条意见，三种答法

下面是虚构的写作示范。审稿人问的是组间差异，只给出两组各自的估计值，还缺哪一步取决于作者手上的材料。

| 作者核实的情况 | 可以怎么处理 |
|---|---|
| 只有分组表，暂时没找到比较结果 | 先找同一模型的交互项或直接对比输出。可以先说明分组估计本身不能回答组间差异，不断言从未检验。 |
| 确认没做直接比较，已删除摘要中的组间优势，编辑允许保留描述 | 可写 “我们没有直接比较两组，已从摘要中删除组间优势的表述。” 若正文仍有比较性措辞，先一并核实。 |
| 已做直接比较，结果还没写进稿件 | 核对差值方向、尺度和区间。可据实说明已做分析，等结果写入后再给出稿内位置。若编辑明确要求报告比较结果，仅删除结论仍需另行说明。 |

如果上轮只补了分组表，复审可能会问直接比较的结果在哪里。若审稿人只要求删除无法支持的优势表述，相关段落又已改完，可以先核对修订稿，避免无目的地加做分析。更多例子见[复审追问指南](academic-response/references/followups.md#中文)。

### 本地使用

中文显示名为 **回复学术审稿意见skill**。中英文均使用 `academic-response` 作为技能标识。

将 `academic-response/` 整个目录放到支持 `SKILL.md` 的工具所使用的技能目录，保留 `agents/` 和 `references/` 结构。只想浏览内容时，可以先看[逐点回复核查指南](academic-response/references/reply.md#中文)。

在项目根目录运行以下命令即可检查并生成包含运行文件的 ZIP。常规检查需要 Git 和 Python 3，使用标准库，无需下载论文、配置 API 密钥或调用模型。

```sh
python3 -B scripts/check_repo.py
python3 -B scripts/build_skill.py --zip dist/academic-response-v0.3-dev.zip
```

构建器只打包 12 个技能文件。已有同名包的内容不同会停止，开发时请另取输出文件名。双语版改动了技能运行文本。所列分数和校验值对应原始冻结包，双语版尚未接受同样的评估。

### 开发材料

| 内容 | 用途 |
|---|---|
| [7 个专题与来源导航](academic-response/SKILL.md#中文) | 按争议选择测量、对照、统计、适用范围、偏倚、主张或可复核性材料 |
| [64 条争议](knowledge/index.md#中文) | 从 16 篇开发论文中整理的审稿意图、证据缺口和回复依据 |
| [15 条后续追问](knowledge/followups.md#中文) | 查看同一审稿人在下一轮仍关心的具体问题 |
| [9 种处理情境](knowledge/strategies.md#中文) | 对照何时补证据、收窄结论、解释限制或保留异议 |
| [维护方法](knowledge/maintenance.md#中文) | 从结构化记录生成案例，按公开文件与页码追溯证据 |

论文 PDF、候选论文总表、独立验证题、原始答卷、评分映射与本机换机资料均留在本地。仓库仅保留开发案例的归纳、短定位语、出处和验证汇总。重新公开或分发前须逐项核对相应材料的使用条件。

### 贡献者

- **[peiyanggao](https://github.com/peiyanggao)** 创建并维护本技能。
- **[GPT（OpenAI Codex）](https://github.com/codex)** 协助编写双语文档、修改代码并运行验证检查。
