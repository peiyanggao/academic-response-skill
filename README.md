# Academic Response Skill

给准备修回论文的作者。先读清审稿人和编辑在问什么，再判断哪条证据会改变修订方案。作者确认实际完成的工作后，技能可以起草英文逐点回复，核对回信和稿件是否一致。

**当前分支为 v0.3 开发候选版。** 在 8 个真实复审案例中，v0.3 有 5 题获两评满分，v0.2 有 2 题。另 8 个模拟修回咨询，两版均为 9.625/10。保留两个旧版对照。[查看验证结果与局限](docs/validation.md)

[技能入口](academic-response/SKILL.md) · [案例知识库](knowledge/README.md) · [开发与检查](CONTRIBUTING.md) · [v0.2 验证版](https://github.com/peiyanggao/academic-response-skill/tree/v0.2-validation)

## 从一条意见开始

> Reviewer 2 asks whether the estimates differ between subgroups. 我有两组各自的估计值和置信区间，手头没有组间差异的检验结果。现在可以怎么回？

先查两组是否使用同一结局和时间窗，再找组间差值、交互项或对应的分析输出。若暂时只能核实各组估计，可以描述它们，说明这些信息能支持的判断范围。没有拿到检验结果，不能代作者写成“我们没有做过检验”。

只需解释意见时，可以直接贴脱敏后的来信。需要回信时，再补充原稿关键句、相应结果、已经完成的改动和仍待确认的事项。作者在发信前应逐条复核数字、图表编号、修改位置和关键事实。

## 同一条意见，三种答法

下面是虚构的写作示范。审稿人问的是组间差异，只给出两组各自的估计值，还缺哪一步取决于作者手上的材料。

| 作者核实的情况 | 可以怎么处理 |
|---|---|
| 只有分组表，暂时没找到比较结果 | 先找同一模型的交互项或直接对比输出。可以先说明分组估计本身不能回答组间差异，不断言从未检验。 |
| 确认没做直接比较，已删除摘要中的组间优势，编辑允许保留描述 | 可写 “We did not directly compare the groups. We have removed the claim of a between-group advantage from the abstract.” 若正文仍有比较性措辞，先一并核实。 |
| 已做直接比较，结果还没写进稿件 | 核对差值方向、尺度和区间。可据实说明已做分析，等结果写入后再给出稿内位置。若编辑明确要求报告比较结果，仅删除结论仍需另行说明。 |

如果上轮只补了分组表，复审可能会问直接比较的结果在哪里。若审稿人只要求删除无法支持的优势表述，相关段落又已改完，可以先核对修订稿，避免无目的地加做分析。更多例子见[复审追问指南](academic-response/references/followups.md)。

## 本地使用

将 `academic-response/` 整个目录放到支持 `SKILL.md` 的工具所使用的技能目录，保留 `agents/` 和 `references/` 结构。只想浏览内容时，可以先看[逐点回复核查指南](academic-response/references/reply.md)。

在项目根目录运行以下命令即可检查并生成包含运行文件的 ZIP。常规检查需要 Git 和 Python 3，使用标准库，无需下载论文、配置 API 密钥或调用模型。

```sh
python3 -B scripts/check_repo.py
python3 -B scripts/build_skill.py --zip dist/academic-response-v0.3.zip
```

构建器只打包 12 个技能文件。已有同名包的内容不同会停止，开发时请另取输出文件名。

## 开发材料

| 内容 | 用途 |
|---|---|
| [7 个专题与来源导航](academic-response/SKILL.md) | 按争议选择测量、对照、统计、适用范围、偏倚、主张或可复核性材料 |
| [64 条争议](knowledge/index.md) | 从 16 篇开发论文中整理的审稿意图、证据缺口和回复依据 |
| [15 条后续追问](knowledge/followups.md) | 查看同一审稿人在下一轮仍关心的具体问题 |
| [9 种处理情境](knowledge/strategies.md) | 对照何时补证据、收窄结论、解释限制或保留异议 |
| [维护方法](knowledge/maintenance.md) | 从结构化记录生成案例，按公开文件与页码追溯证据 |

论文 PDF、候选论文总表、独立验证题、原始答卷、评分映射与本机换机资料均留在本地。仓库仅保留开发案例的归纳、短定位语、出处和验证汇总。重新公开或分发前须逐项核对相应材料的使用条件。
