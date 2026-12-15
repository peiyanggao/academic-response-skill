# Development builds and validation / 开发版本与验证记录

[English](#english) · [中文](#中文)

## English

[Project home](../README.md#english) · [Compare runtime sources](https://github.com/peiyanggao/academic-response-skill/compare/v0.1-pilot...v0.2-validation) · [Next checks](../CONTRIBUTING.md#english)

**Findings.** The v0.3 candidate identified specific concerns more often in real follow-up predictions. It tied v0.2 on mean simulated consultation score and fell short of the criteria for priority testing. Keep the candidate and both earlier comparators. These results cannot establish effects on acceptance rates, real authors’ preferences or performance across disciplines.

### Reproducible runtime builds

| Tag or commit | Purpose | SHA-256 of the original local ZIP |
|---|---|---|
| [v0.1-pilot](https://github.com/peiyanggao/academic-response-skill/tree/v0.1-pilot) | Phase 4 pilot | `f24dbad52c6ff4666df8ab9220a7c05ed072ff5fee37d10a7f33304e896a0e57` |
| [v0.2-validation](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation) | Phase 6 validation | `97134828fe2b9a270187858c184ab1792b48b00d14c8a2db9a7593cebb598f20` |
| [v0.3 · 84cb257](https://github.com/peiyanggao/academic-response-skill/commit/84cb257cecc1e63a5d11921abeb1d0011bbec7eb) | Phase 6.6 development candidate | `286a9237d1efb2d8fc60e88fbd67f757c9378abf082609532e9f15cc6fd592a1` |

Both tags came from existing frozen packages and were rebuilt and compared byte for byte on import to Git. Only the skill entry point and the guides on replies, claims and verification differ between those two builds. The changes distinguish missing information from work never done, preserve outcome scope and check analysis completion separately from manuscript revisions. The hashes refer to packages created by this project’s builder. GitHub’s source archives contain additional files.

**Bilingual build.** To reproduce a historical package, use the tag or commit in its row. The current English and Chinese runtime text changes the ZIP hash. No scores below were obtained with the bilingual build.

### Phase 6.6 · Paired comparison of v0.3

On 2026-12-14, the v0.3 [follow-up guide](../academic-response/references/followups.md#english) drew on nine existing cases to compare continued questioning with explicit acceptance. Evidence selection, revision choices and letter checks also changed. The library still covers 16 papers and 64 issues.

| Build | Real predictions / 2 | Correct direction | Full credit from both raters | Full credit on actual follow-ups | Simulated consultations / 10 |
|---|---:|---:|---:|---:|---:|
| v0.1 | 1.250 | 7/8 | 3/8 | 1/5 | 9.750 |
| v0.2 | 1.125 | 7/8 | 2/8 | 0/5 | 9.625 |
| v0.3 | 1.500 | 7/8 | 5/8 | 3/5 | 9.625 |

Each build ran in eight independent sessions. Each session predicted the next feedback for a new paper from first-round material, then separately handled a three-round consultation on a different fictional manuscript. The 24 sessions produced 96 answers. Two independent model sessions scored anonymized answers step by step, yielding 192 ratings. Each task type had eight equally weighted items and its own score.

**Real predictions.** Five cases had explicit continued questioning and three had explicit acceptance. Direction and specific matches were scored separately. Prespecified equivalence criteria allowed correct predictions of acceptance. The mean advantage of v0.3 over v0.2 was 0.375, ranging from 0.286 to 0.429 when one paper at a time was omitted. All three builds predicted another question about one alternative that the reviewer had accepted. Two full-credit answers identified the concern but differed from the historical action. Other guidance varied across builds, so the contribution of the new guide cannot be isolated.

**Simulated consultations.** Each build first chose up to two files from a list. The next step supplied only the chosen contents. All builds then received the same author confirmation and draft for checking. All three selected the anticipated combination on all eight items, leaving missed-file performance untested. No prespecified critical factual error was flagged by both raters for any build.

- Against v0.2, v0.3 won one item on revision costs and limitations, lost one for omitting a pending update in the English draft and tied six. The mean difference was 0, ranging from −0.143 to +0.143 when the same item was omitted from each build. A 0.5-point threshold still gave one win, six ties and one loss. A 1.5-point threshold gave eight ties.
- Against v0.1, v0.3 had zero wins, seven ties and one loss, averaging 0.125 points lower. All three builds sometimes omitted a comparator limitation or a condition required by an alternative.
- Priority testing required at least two net wins over v0.2, a positive mean difference in every leave-one-out comparison, no critical error confirmed by both raters and no drop in mean real prediction score. Only the last two criteria were met.

**Limitations and next steps.** Prompts were paraphrased. Each build answered each item once. The platform’s default model generated and judged answers. Raters agreed on all 24 prediction scores and 216 subjective consultation judgments. Shared bias is still possible. There are no real-author preferences or cross-model results. Different materials and rubrics preclude subtracting scores across rounds. Future checks should prioritize incomplete evidence, conflicting file versions and actual author rework.

A separate post-unblinding pilot used three revision states for one fictional letter. When the author explicitly confirmed a pending edit, a version with extra location checks captured the status missed by the original. Both versions handled completed and unknown states correctly. This involved one scenario and one review session. The experimental change is excluded from the builds and scores above.

### Phase 5

Of the 24 original pilot papers, 16 were used for development and eight were held out. The unassisted model, generic instructions and full v0.1 scored 9.8125, 9.8125 and 9.9375 out of 10. One paper accounted for the difference. Review of all 72 responses focused on unsupported negative statements and changes to outcome scope.

### Phase 6

Eight new papers contributed one issue each. Each group handled one three-round session per paper. The first round paraphrased public reviewer comments. Later rounds added simulated revision progress, editorial requirements and a draft containing errors. Two independent model sessions anonymously rated 32 submissions containing 96 responses, yielding 64 assessments. All conditions and raters used the same model. No human reviewers participated.

| Group | Mean / 8 | Full credit twice | C vs. group, wins / ties / losses |
|---|---:|---:|---:|
| A · Unassisted model | 7.0625 | 2/8 | 3 / 5 / 0 |
| B · Generic v0.2 instructions | 7.3750 | 2/8 | 1 / 7 / 0 |
| C · Full v0.2 | 7.5625 | 4/8 | — |
| D · Full v0.1 | 7.6875 | 5/8 | 0 / 8 / 0 |

Each paper’s score averaged the two totals. A prespecified critical error confirmed by both raters for one side alone took precedence as a loss. Otherwise, a win required at least a one-point difference. All eight papers had equal weight. Neither rater flagged prespecified critical errors, yet sentence-level checks after unblinding still found risks involving denominators, draft status and factual scope.

- Against v0.1, v0.2 tied on six papers and scored 0.5 lower on two. A half-point threshold gives zero wins, six ties and two losses. Both differences came from the same rating session.
- The new build needed at least two net wins and a positive mean difference after omitting each paper in turn against both the older build and the unassisted model. It met these criteria only against the unassisted model.
- Of 512 individual judgments, 37 failed. Of these, 24 involved first-round evidence selection and 16 came from two items. Some disagreement concerned whether authors must explicitly be asked to paste source material.
- Materials and rubrics changed between rounds, precluding direct score subtraction. Every group received the same subsequent information, so final drafts cannot show how first-round omissions would change a real author’s next reply. The table excludes four regression items and a pilot with four fictional items.

Only aggregate results and limitations are included. Raw submissions, individual comments, mappings, formal recalculation scripts and validation papers remain local. Repository checks cover development sources, the case library and the build. This page alone cannot reproduce the blinded evaluation.

## 中文

[项目首页](../README.md#中文) · [比较运行源码](https://github.com/peiyanggao/academic-response-skill/compare/v0.1-pilot...v0.2-validation) · [下一步检查](../CONTRIBUTING.md#中文)

**结论**　v0.3 在真实复审预测中更常说中具体疑点。模拟咨询与 v0.2 均分相同，未达到优先试用条件。保留开发候选版和两个旧版对照。当前结果不能用于推断论文接收率、真实作者偏好或跨学科效果。

### 可复现的运行版本

| 标签或提交 | 用途 | 本地原始 ZIP 的 SHA-256 |
|---|---|---|
| [v0.1-pilot](https://github.com/peiyanggao/academic-response-skill/tree/v0.1-pilot) | 第四阶段试用版 | `f24dbad52c6ff4666df8ab9220a7c05ed072ff5fee37d10a7f33304e896a0e57` |
| [v0.2-validation](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation) | 第六阶段验证版 | `97134828fe2b9a270187858c184ab1792b48b00d14c8a2db9a7593cebb598f20` |
| [v0.3 · 84cb257](https://github.com/peiyanggao/academic-response-skill/commit/84cb257cecc1e63a5d11921abeb1d0011bbec7eb) | 第 6.6 阶段开发候选版 | `286a9237d1efb2d8fc60e88fbd67f757c9378abf082609532e9f15cc6fd592a1` |

两份标记均来自项目既有的冻结文件。导入 Git 时分别重新构建并逐字节核对。二者只变更技能入口和逐点回复、主张、可复核性三份参考。重点是区分未知和未做、保留结局范围、分别核对分析完成与稿件修改。以上摘要针对项目构建脚本生成的包。GitHub 自动生成的整仓源码归档包含其他文件。

**双语构建说明**　复原历史包时请使用表内对应的标签或提交。当前中英文运行文本会改变 ZIP 的校验值。下列分数均未使用双语版测得。

### 第 6.6 阶段 · v0.3 专项对照

2026-12-14。v0.3 的[复审追问指南](../academic-response/references/followups.md#中文)从原开发组挑选 9 个案例，比较下一轮继续追问和明确认可的条件。同时调整取证、修订选择和回信核对。开发库仍为 16 篇、64 条争议。

| 运行版本 | 真实预测均分 / 2 | 方向正确 | 两评完全命中 | 其中实际追问完全命中 | 模拟咨询均分 / 10 |
|---|---:|---:|---:|---:|---:|
| v0.1 | 1.250 | 7/8 | 3/8 | 1/5 | 9.750 |
| v0.2 | 1.125 | 7/8 | 2/8 | 0/5 | 9.625 |
| v0.3 | 1.500 | 7/8 | 5/8 | 3/5 | 9.625 |

三个版本各 8 个独立会话。每个会话先根据首轮材料预测一篇新论文的下一轮反馈，再独立处理另一篇虚构稿件的三轮咨询。24 个会话共 96 条回答。两个独立模型会话逐步匿名评阅，共 192 项分步评分。每类任务分别按 8 题等权统计，不合成总分。

**真实预测。** 以明确后续反馈为条件，选取 5 项继续追问和 3 项明确认可。方向和具体命中分开报告。命中按事先列出的等价条件判定，包含对明确认可的正确判断。v0.3 比 v0.2 平均高 0.375，逐篇去一时高 0.286 到 0.429。三个版本都将一项已获认可的替代方案判断为仍会追问。两处满分答复抓住了具体疑点，但与历史动作仍有差别。各版本其他指引也有不同，无法单独归因于新增指南。

**模拟咨询。** 首先从目录中选择至多两份文件。下一步只提供选中内容。最后给三版相同的作者确认和待校对草稿。8 题中三个版本都恰好选到预列组合，尚未检验遗漏关键文件时的应对。三版均无两评同时标记的预列关键事实错误。

- v0.3 对 v0.2 在修订代价和限制上赢 1 题，英文稿遗漏一处尚未同步的修改状态而输 1 题，另 6 题平。两版均分差为 0。每次剔除同一题后，差值为 −0.143 到 +0.143。按 0.5 分划界仍是 1 胜 6 平 1 负，按 1.5 分划界为 8 平。
- v0.3 对 v0.1 为 0 胜 7 平 1 负，咨询均分低 0.125。新旧三版都曾漏说对照条件的限制或备选方案仍依赖的条件。
- 事前约定对 v0.2 至少净胜 2 题、逐题去一的平均差始终为正、无双评确认的关键错误，且真实预测均分不降低，才列为优先试用。后两项满足，前两项未满足。

**限制和后续。** 题面经过转述，每题每版只生成一次。评阅与作答使用同一平台默认模型。两评对 24 份预测得分和 216 项咨询主观判断完全一致，仍可能有共同偏差。没有真实作者偏好或跨模型数据。新旧量表和材料不同，不能跨轮相减。下一轮优先检验不完整的材料、文件版本冲突及作者实际返工量。

揭盲后另用同一虚构来信的三种修改状态做小试。仅在作者明确某处尚未修改时，增加逐处核对提示的实验包补出了原包遗漏的状态。已修改、未知两种情况两版均处理正确。只有一个场景和一个评阅会话，实验改动未纳入上述版本和得分。

### 第五阶段

原始试点的 24 篇论文中，16 篇用于开发，8 篇留出。普通模型、通用指令、v0.1 完整版分别获得 9.8125、9.8125、9.9375 分，满分 10 分。差距集中在一篇论文。随后逐条复盘 72 条回答，重点处理无依据的否定和结局范围改变。

### 第六阶段

另选 8 篇新论文，每篇一个审稿争议，每组一个三轮会话。首轮转述公开审稿意见，后续加入模拟的修改进度、编辑要求和待校对的错稿。共 32 份答卷、96 条回答，两个独立模型会话匿名评阅，产生 64 份评分。所有条件及评阅均使用同一模型，未引入人类评审。

| 组别 | 均分，满分 8 | 两次都满分 | C 对该组的胜 / 平 / 负 |
|---|---:|---:|---:|
| A　普通模型 | 7.0625 | 2/8 | 3 / 5 / 0 |
| B　v0.2 通用指令 | 7.3750 | 2/8 | 1 / 7 / 0 |
| C　v0.2 完整版 | 7.5625 | 4/8 | — |
| D　v0.1 完整版 | 7.6875 | 5/8 | 0 / 8 / 0 |

每篇取两次总分的均值。预列的关键错误经两评确认且只有一方出现时优先判负，其余以相差至少 1 分判胜负。8 篇等权。两评均未标记预列关键错误，但揭盲后的逐句核查仍发现分母、草稿身份和事实范围等风险。

- v0.2 对 v0.1 有 6 篇同分，另 2 篇各低 0.5 分。以半分为界时为 0 胜 6 平 2 负。两处差距来自同一个评阅会话。
- 预设条件要求新版对旧版、对普通模型都至少净胜 2 篇，且逐篇去一后的平均分差始终为正。只有对普通模型达到要求。
- 512 次单项判定中有 37 次未通过，其中 24 次涉及首轮取证，16 次集中在两题。部分分歧涉及是否必须明确要求作者贴出材料。
- 两轮题目和量表不同，分数不可跨轮相减。所有组都收到相同的后续材料，因此末轮成稿不能反映首轮遗漏会怎样影响真实作者的下一次回复。四道旧题复测与四道虚构题小试均未计入本表。

这里只保留汇总和限制。原始答卷、逐项评语、映射、正式复算程序与验证论文文件保存在本地研究工作区。仓库检查验证的是开发源码、知识库和构建过程，无法仅凭本页重新进行盲评。
