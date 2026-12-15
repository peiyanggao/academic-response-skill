# Development builds and validation / 开发版本与验证记录

[English](#english) · [中文](#中文)

## English

[Project home](../README.md#english) · [Compare runtime sources](https://github.com/peiyanggao/academic-response-skill/compare/v0.1-pilot...v0.2-validation) · [Next checks](../CONTRIBUTING.md#english)

**Findings.** Keep both versions for further evaluation. The newer version showed some advantages over an unassisted model. Against the older version it fell short of the prespecified criteria for broader evaluation. These results cannot establish effects on acceptance rates, real authors’ preferences or performance across disciplines.

### Reproducible runtime builds

| Tag or commit | Purpose | SHA-256 of the original local ZIP |
|---|---|---|
| [v0.1-pilot](https://github.com/peiyanggao/academic-response-skill/tree/v0.1-pilot) | Phase 4 pilot | `f24dbad52c6ff4666df8ab9220a7c05ed072ff5fee37d10a7f33304e896a0e57` |
| [v0.2-validation](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation) | Phase 6 validation | `97134828fe2b9a270187858c184ab1792b48b00d14c8a2db9a7593cebb598f20` |

Both tags came from existing frozen packages and were rebuilt and compared byte for byte on import to Git. Only the skill entry point and the guides on replies, claims and verification differ between those two builds. The changes distinguish missing information from work never done, preserve outcome scope and check analysis completion separately from manuscript revisions. The hashes refer to packages created by this project’s builder. GitHub’s source archives contain additional files.

**Bilingual build.** To reproduce a historical package, use the tag or commit in its row. The current English and Chinese runtime text changes the ZIP hash. No scores below were obtained with the bilingual build.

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

**结论**　保留两个版本继续验证。新版对普通模型有局部优势，对旧版尚未达到预设的扩大验证条件。当前结果不能用于推断论文接收率、真实作者偏好或跨学科效果。

### 可复现的运行版本

| Git 标签 | 用途 | 本地原始 ZIP 的 SHA-256 |
|---|---|---|
| [v0.1-pilot](https://github.com/peiyanggao/academic-response-skill/tree/v0.1-pilot) | 第四阶段试用版 | `f24dbad52c6ff4666df8ab9220a7c05ed072ff5fee37d10a7f33304e896a0e57` |
| [v0.2-validation](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation) | 第六阶段验证版 | `97134828fe2b9a270187858c184ab1792b48b00d14c8a2db9a7593cebb598f20` |

两份标记均来自项目既有的冻结文件。导入 Git 时分别重新构建并逐字节核对。二者只变更技能入口和逐点回复、主张、可复核性三份参考。重点是区分未知和未做、保留结局范围、分别核对分析完成与稿件修改。以上摘要针对项目构建脚本生成的包。GitHub 自动生成的整仓源码归档包含其他文件。

**双语构建说明**　复原历史包时请使用表内对应的标签或提交。当前中英文运行文本会改变 ZIP 的校验值。下列分数均未使用双语版测得。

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
