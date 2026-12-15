# Development builds and validation / 开发版本与验证记录

[English](#english) · [中文](#中文)

## English

[Project home](../README.md#english) · [Compare runtime sources](https://github.com/peiyanggao/academic-response-skill/compare/v0.1-pilot...v0.2-validation) · [Next checks](../CONTRIBUTING.md#english)

**v0.4.2 is a development candidate.** The [decision guide](../academic-response/references/decision.md#english) asks what a further analysis could change. These checks have yet to establish that the new version makes better decisions than v0.4.1.

### Phase 6.10 · When is the evidence enough?

We wrote eight pairs of fictional requests and fixed the criteria before revising the guide. Within each pair one line changed. A pair passed only if both answers used the decisive evidence and recommended a suitable action. We scored each answer separately for action, evidence, when to stop and accuracy about what was done or known. Each item was worth one point. We also flagged unnecessary work presented as mandatory and advice to stop despite an unresolved requirement or conflict.

Eight fresh sessions each answered four unrelated requests. The two versions received the same tasks with the two halves of a pair in separate sessions. Two further sessions scored the 32 answers with version labels hidden. Both used the same model and agreed on 125 of 128 judgments.

| Version | First reading, pairs | First reading, points | Second reading, pairs | Second reading, points |
|---|---|---|---|---|
| v0.4.1 | 7/8 | 63/64 | 8/8 | 63/64 |
| v0.4.2 | 7/8 | 63/64 | 8/8 | 64/64 |

The readings differed over whether descriptive means should be retained when the requested comparison could not be recovered, and whether one answer explained how far to trace a conflicting result. Neither reading flagged either kind of serious error. After seeing these scores, we tried four additional pairs with evidence spread across files. A single masked reading gave each version 4/4 pairs and 32/32 points. We checked the underlying calculations and record versions separately.

We also replayed all eight Phase 6.6 requests with each version. One masked reading found the same pattern for both. Seven predictions matched the direction of the next review. Three met the full historical criterion, four were partial and one missed. All eight answers per version gave a reason and a specific record to check. A useful check can accompany a wrong prediction. We had seen the histories before and kept this exercise separate from the fictional pairs.

The developer designed the fictional tasks and revised the guide. Near-perfect scores leave little room to detect improvements. The sessions may share errors. We did not measure author time, acceptance rates or performance on new manuscripts.

### Phase 6.9 · Decisions after a first reply

We fixed the sampling order, selected one issue per paper from six public review histories new to this project and froze the inputs and criteria before testing. Each of 18 fresh sessions saw an anonymized account of the request and the authors’ first answer. They had no network access or later correspondence. The model may already know published papers. Two readings with the same model scored the anonymous answers before we revealed the versions. They agreed on 67 of 72 judgments. Shared errors remain possible.

Each reading assigned one point per issue for each of four criteria. Did the answer understand the request, distinguish reported from verified evidence, identify a check that changes the decision and specify when to stop? The totals below apply only to the original builds.

| Condition | Reading 1 (out of 24) | Reading 2 (out of 24) |
|---|---|---|
| Unassisted | 21 | 18 |
| [Bilingual v0.3](https://github.com/peiyanggao/academic-response-skill/commit/2d239e36bd048cc3fde7caa628246e260c5ae7d6) | 23 | 21 |
| [Bilingual v0.4](https://github.com/peiyanggao/academic-response-skill/commit/b2ba5c0b3f84bbe3c3ea7302e213114d88d9d7d4) | 23 | 23 |

Only two of the six records showed what the same reviewer decided about the specific issue. One required no further comparison. The other raised a concrete exception. All three conditions missed both outcomes. We left four cases unscored because the next comment addressed a related issue or a narrower claim, the next round was unavailable or the reviewer changed. Publication alone gives no answer to this question.

We revised the [follow-up guide](../academic-response/references/followups.md#english) and [Word search](../academic-response/references/verification.md#english). A search could previously match an artificial value formed by joining a deleted number to its replacement. The [offline tests](../scripts/test_runtime.py) cover this failure. On three targeted repeats, v0.4.1 still suggested an optional comparison before checking whether the author needed it in one case. We kept these repeats separate from the table.

In a separate masked reading on two additional papers, v0.4 and v0.4.1 each scored 4/4 on one and 3/4 on the other. Neither paper had an assessable follow-up on the selected issue. The same two builds scored 4/4 on both fictional tasks in which only the editor’s final requirement changed. These small checks establish neither general superiority nor time saved by authors.

The SHA-256 values of the local ZIPs were `5d246abb0e5b8d0241ad8b32dde849465d498538616811cee5654b98c6d0065a` for v0.3, `06979ef5452b4cbbcbba2ddbfd31c8ed69431fc1cf4d07e10b9fd5680de4e076` for v0.4 and `137a7a1ddc972bca0b38adcdca5d70a36182b72c25f18cf30b49ba96fd77ce0e` for v0.4.1.

### Phase 6.8 development checks

Three fictional tasks exercised file checks, method verification and concise drafting. Both bilingual builds met the planned conditions. These examples do not show an advantage over v0.3. Earlier comparisons use different versions and tasks.

We fixed the inputs and four criteria per task before collecting answers. Each task went to three fresh sessions of the same model, one unassisted, one using [bilingual v0.3](https://github.com/peiyanggao/academic-response-skill/commit/566b1e29e8b55549d4d249464a29d72d3427333e) and one using the first v0.4 build. The evaluator used anonymous labels until judgments were recorded. The sessions had local files and no network. The same model evaluated the outputs, so correlated errors are possible.

| Task | Unassisted | Bilingual v0.3 | Initial v0.4 |
|---|---|---|---|
| Compare a marked manuscript, analysis output and submission status | All four met | All four met | All four met |
| Trace an archived software call and interval calculation | All four met | All four met | All four met |
| Explain rounded counts and revision status in a short reply | Three met, one partial | All four met | All four met |

Part of the manuscript task closely matched a v0.4 example and only checks use of that example. The unassisted short draft added a future commitment. All three method answers interpreted an argument without a documented function signature. The initial v0.4 method answer also promised a revision without the author’s agreement. Both method findings fell outside the original rubric. We revised the [verification](../academic-response/references/verification.md#english) and [reply](../academic-response/references/reply.md#english) guides to check parameter meaning and author consent to commitments.

On the second v0.4 build, three fresh sessions repeated the tasks as regression checks. All retained the required facts and the method answer omitted the unsupported interpretation. Two additional sessions received a matched example with or without the archived function definition. Only the session with the definition identified the parameter. Both preserved the author’s explicit plan. These five checks were targeted after the first review. They cannot establish general improvement or validate external source retrieval.

The local ZIP hashes were `a3a2b1ef3ba0e9912246221ecee6768c7e0e85947abde35db215c63f28de56b8` for bilingual v0.3, `9901f5abbe2cad16761848bd02a9183d2cde0e8d855d5959c2bc06970b10ed5c` for initial v0.4 and `b3c25c2749009d80bcd69a01ae912e533f8f14e2d7c7c7f5ace0840500a0edd7` for the second v0.4 build. The [offline tests](../scripts/test_runtime.py) exercise the packaged tools. No author time, editor outcome or acceptance rate was measured.

One regression answer assigned a change to the correct point in the English letter but to another point in the Chinese notes. The updated guide requires matching each text to the original request, even for several points from one editor. We applied that check to the recorded answer. The scores above apply to the earlier builds. The updated ZIP has SHA-256 `06979ef5452b4cbbcbba2ddbfd31c8ed69431fc1cf4d07e10b9fd5680de4e076`.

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

**v0.4.2 为开发候选版。** [决策指南](../academic-response/references/decision.md#中文)要求先判断补分析可能改变什么。现有检查尚不能证明新版的判断优于 v0.4.1。

### 第 6.10 阶段 · 证据到哪里就够了

修订指南前，先写好八对虚构问题并固定判据。每对只改一行。两道题都用对关键证据、给出恰当行动，才算这对通过。每份答卷分四项评分，每项 1 分，分别看行动、证据、停止条件和对已做或已知事项的准确表述。另记两类严重错误，分别是将多余工作列为必做，或在仍有要求未满足、实质矛盾未解决时建议收尾。

八个新会话各回答四个不相关的请求。两版题目相同，同一对中的两题分在不同会话。另用两个会话分别评阅隐去版本的 32 份答卷。两次使用同一模型，128 项判断中有 125 项一致。

| 版本 | 第一次通过对数 | 第一次得分 | 第二次通过对数 | 第二次得分 |
|---|---|---|---|---|
| v0.4.1 | 7/8 | 63/64 | 8/8 | 63/64 |
| v0.4.2 | 7/8 | 63/64 | 8/8 | 64/64 |

分歧涉及两点。一是无法恢复所求的比较时是否仍须保留描述性均值，二是一份答卷是否交代了矛盾结果的影响要追查到哪里。两次均未标记上述两类严重错误。看到分数后，另用四对证据分散在多个文件中的问题补查。一次匿名评阅中，两版均通过 4/4 对，得分均为 32/32。另行复核了原始材料中的计算与记录版本。

两版还分别重做了第 6.6 阶段全部八道旧题。一次匿名评阅下，两版结果相同。七题判断对了下一轮是否追问的方向。按历史判据，三题完全命中，四题部分命中，一题未命中。两版各八份答卷都给出了理由和具体核查位置。核查建议可以有用，预判仍可能出错。开发者已见过这些历史结果，故单列此次回归。

虚构题和指南由同一开发者编写。两版得分都接近满分，难以区分改进。不同会话可能犯相同的错误。未测量真实作者的耗时、论文接收率或新来稿上的表现。

### 第 6.9 阶段 · 首轮回复后如何决定下一步

先固定抽样顺序，从本项目未用过的六篇公开审稿往来中每篇选一个争议点，作答前固定题面和判据。18 个独立会话分别看到匿名转述的请求和作者首答，无法联网或查阅后续往来。模型可能已经见过公开论文。同一模型两次评阅匿名答卷，记录判断后揭示版本。72 项判断中有 67 项一致，仍可能存在共同偏差。

每次评阅按四个标准逐题计分，每项 1 分。看答卷能否读准请求、分清作者报告和已核实的证据、提出能改变决定的具体核查、说明何时能停。下表只对应最初参测的版本。

| 条件 | 评阅一（满分 24） | 评阅二（满分 24） |
|---|---|---|
| 不加载技能 | 21 | 18 |
| [双语 v0.3](https://github.com/peiyanggao/academic-response-skill/commit/2d239e36bd048cc3fde7caa628246e260c5ae7d6) | 23 | 21 |
| [双语 v0.4](https://github.com/peiyanggao/academic-response-skill/commit/b2ba5c0b3f84bbe3c3ea7302e213114d88d9d7d4) | 23 | 23 |

六篇中只有两篇能看出同一位审稿人对具体问题的后续判断。一篇无需再补比较，一篇追问了一个具体例外。三组在这两篇上都未命中。另四篇分别涉及相邻新问题、只认可较窄结论、看不到下一轮或换了审稿人，均不计分。仅凭发表无法判定单项是否获认可。

我们修订了[复审追问指南](../academic-response/references/followups.md#中文)和 [Word 检索](../academic-response/references/verification.md#中文)。原先可能把已删除的数字和替换值拼成一个并不存在的数值，现已用[离线测试](../scripts/test_runtime.py)覆盖。另用 v0.4.1 定向重做三道原题，有一题仍在确认作者是否需要之前就建议补一项可选比较。三道回归题不并入上表。

另取两篇论文做一次匿名评阅，v0.4 和 v0.4.1 在第一题均得 4/4，第二题均得 3/4。两篇都无法核实所选争议的后续判断。另两道虚构题只改变编辑最后的要求，两版每题均得 4/4。样本很小，尚无法证明哪个版本普遍更好，亦未测量作者节省的时间。

本轮本地 ZIP 的 SHA-256 分别为 v0.3 的 `5d246abb0e5b8d0241ad8b32dde849465d498538616811cee5654b98c6d0065a`，v0.4 的 `06979ef5452b4cbbcbba2ddbfd31c8ed69431fc1cf4d07e10b9fd5680de4e076` 和 v0.4.1 的 `137a7a1ddc972bca0b38adcdca5d70a36182b72c25f18cf30b49ba96fd77ce0e`。

### 第 6.8 阶段开发检查

三项模拟任务分别检查文件核对、方法查证和短回复。两份双语构建都满足了预设条件。本次没有证据表明 v0.4 优于 v0.3。早期对照使用的版本和题目不同。

先固定输入和每题四个判据。每题各用三个同一模型的独立会话，分别不加载技能、使用[双语 v0.3](https://github.com/peiyanggao/academic-response-skill/commit/566b1e29e8b55549d4d249464a29d72d3427333e) 和使用第一份 v0.4 构建。评阅者在记录判断后才揭示代号。各组只能用本地材料，没有联网。评阅也使用同一模型，可能出现共同偏差。

| 任务 | 无技能 | 双语 v0.3 | v0.4 初版 |
|---|---|---|---|
| 对照带修订标记的稿件、分析输出和提交进度 | 四项满足 | 四项满足 | 四项满足 |
| 追溯存档软件调用和区间计算 | 四项满足 | 四项满足 | 四项满足 |
| 在短回复中解释舍入计数及修订状态 | 三项满足，一项部分满足 | 四项满足 | 四项满足 |

文件核对题中的一项和 v0.4 指南示例很接近，只宜用于检查示例中的做法。无技能组的短回复添加了未经确认的承诺。三份方法题回答均在未见函数定义时推断了参数含义，初版 v0.4 的方法题答复还代作者承诺了未经确认的修改。这两项方法题发现不在预设评分中。随后修订了[核查指南](../academic-response/references/verification.md#中文)和[逐点回复](../academic-response/references/reply.md#中文)，要求核实参数含义及作者是否同意承诺。

第二份 v0.4 构建用三个新会话重测原题，均保留了所需事实，方法题不再添加缺少依据的解释。另两个会话分别收到提供和未提供存档函数定义的同一情境。仅有定义的一组指出了参数含义，两组都保留了作者明确的计划。这五次检查针对首次评阅的发现设计，无法证明普遍改善或外部资料检索能力。

本地 ZIP 的校验值分别为双语 v0.3 的 `a3a2b1ef3ba0e9912246221ecee6768c7e0e85947abde35db215c63f28de56b8`，v0.4 初版的 `9901f5abbe2cad16761848bd02a9183d2cde0e8d855d5959c2bc06970b10ed5c` 和 v0.4 第二版的 `b3c25c2749009d80bcd69a01ae912e533f8f14e2d7c7c7f5ace0840500a0edd7`。[离线测试](../scripts/test_runtime.py)检查包内工具。本次没有测量作者用时、编辑后续决定或接收率。

一份复测答卷在英文回信中将一项修改列在正确的编号下，中文说明却将其列在另一条意见下。当前指南要求分别把说明与回信对回原请求，也覆盖同一位编辑提出多点意见的情形。已用原答复核这条规则。上面的评分只适用于先前的构建。更新后的 ZIP 校验值为 `06979ef5452b4cbbcbba2ddbfd31c8ed69431fc1cf4d07e10b9fd5680de4e076`。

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
