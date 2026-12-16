# Data and verification methods / 数据说明与复查方法

[English](#english) · [中文](#中文)

## English

[Library](README.md#english) · [Issue index](index.md#english) · [Follow-ups](followups.md#english)

### Sources and sampling

The current development set is fixed at D01–D16, with four items per paper. Priority went to issues with a matched reply, a potential change in evidence assessment or a useful comparison with another response. Selection aimed for diverse designs and feedback, without random sampling. One issue can span several comments and one comment can contain several issues. General feedback may appear under several issues in the same paper.

Titles, online dates, journals, DOIs, public links, PDF page counts and file sizes come from the corresponding development records in the local manifest. Article types follow the first published page. D13 says Articles there and was called a Letter during review. The maintainers summarized the study designs.

Count pages from 1 in each article and review PDF separately. Identify the version and speaker before pairing a comment with its answer. Some files group every review before the replies, so later feedback may have lower page numbers. D04 pp. 21, 63 and 73 are dividers. D08 p. 41 is blank. D09 p. 17 and D13 p. 50 have short text or footers only. These low-text pages were rendered and checked.

### Fields

The [structured source](cases.json) includes topics, feedback categories and 16 papers. Each paper’s `sources` describes both documents. Its `history` describes visible rounds and constraints. Its `issues` lists individual disputes.

Schema 2 keeps the original Chinese fields. Add English alongside each descriptive field using the `_en` suffix, including `topics_en`, `feedback_types_en`, `study_en`, `history_en`, `text_en` and `strategies_en`. Keep strategy arrays in matching order. Translate round, speaker and point labels when they contain Chinese. Share IDs, official titles, bibliographic metadata, links, page numbers and exact search fragments across languages.

| Field | Meaning |
|---|---|
| `id`, `topic`, `title` | Stable ID, primary topic and lookup title. The decimal suffix records the library order. |
| `round`, `speaker`, `point` | Version or round, speaker and available point number. Q numbers can come from the authors’ replies. |
| `comment` | Paraphrase of the explicit requirement, suggestion or question. |
| `claim`, `possible_concern`, `first_check` | Claim to check, possible intent and evidence to inspect first. These are interpretations. Never quote them as manuscript or reviewer wording. |
| `response`, `strategies` | Paraphrased reply and the maintainers’ classification of the entire response, which may include later actions. |
| `feedback_type`, `feedback` | Category and paraphrase of the feedback. A later author answer is `reply`. A further assessment is `last`. Missing feedback leaves resolution unknown. |
| `publication` | Relevant facts checked in the paper. An extra location uses `also`. A `partial` flag identifies an unverified supplement or version match. |
| `remaining` | The maintainers’ assessment of open interpretations, evidence limits or risks in transferring the lesson. |

Sourced fields include PDF `pages`, a short `phrase` and, where applicable, paraphrased `text`. Case, punctuation and hyphens can vary by extractor. A page range covers one passage or closely related passages. The phrase must occur somewhere in that range. Distinguish a restated reviewer comment from the authors’ own answer.

A clear continuation of the same issue is `followup`. An assessment of the item is `specific` and may be qualified or critical. Overall feedback alone is `general`. A related question from the same reviewer is `related`, and from another reviewer it is `cross_reviewer`. No matching feedback is `unknown`. A decision in the same round cannot substitute for item-level feedback.

### Verify the records

Run these commands from the repository root. The first compares generated pages byte for byte with fresh renders of the records. The second also requires `pypdfium2` and checks paths, sizes, page counts and search fragments across 32 development PDFs. Both are read-only.

```sh
python3 knowledge/build.py --check
python3 knowledge/build.py --check --pdf
```

Edit both languages in the relevant `cases.json` entries. Run `python3 knowledge/build.py --pdf` to regenerate the case pages, index and follow-ups. Then run `python3 scripts/build_skill.py --write-index` to refresh the skill source guide. The maintainers write the library home, scenarios and this page. Review them when groups, counts or evidence change. The [runtime selection](runtime_cases.json) currently includes four issues from each of 16 papers. New development papers or extra issues require a separate selection decision. Keep incoming files, staging data and test materials in the [offline corpus](../corpus/README.md#english).

Location checks cover paths, sizes and selected passages. They cannot verify a file byte for byte. Reread both summaries against the source. These checks cannot assess interpretation, confirm that code runs, establish supplement completeness or verify what an author did in a particular revision.

### Further development

Repository pages link to public files in their original page order. With the 32 local PDFs, add `--local-links` to generate untracked copies under `knowledge/offline/` linked to local material. Use `--check --local-links` to check both sets. Default builds and repository checks need no downloads.

- For an initial interpretation, keep only comments visible in that round and manuscript material actually supplied. Later case feedback may inspire conditional questions. Keep known historical follow-ups separate from current explicit requirements.
- These 16 papers informed the rules. Rewritten items from them are development checks. For independent blinded testing, prepare separate inputs and hide identities, later feedback, historical replies and clues from final papers.
- This directory contains development material. Check attribution, licenses and sharing limits for each file before public release. Original PDFs and long excerpts stay outside the case library.

## 中文

[知识库首页](README.md#中文) · [争议索引](index.md#中文) · [追问对照](followups.md#中文)

### 资料和取样

本版以开发组 D01–D16 为固定范围，每篇选 4 项。有多个候选时，优先保留能配对作者答复、会改变证据判断或能与其他处理方式对照的争议。研究设计和反馈情形用于增加差异，不代表随机抽样。一个问题可能涉及多段评论，一段评论也可能含多个问题。相同的后续总评可出现在同一论文的多项记录中。

论文题名、在线发表日期、期刊、DOI、公开文件地址、PDF 页数和文件大小 来自本地材料清单中对应的开发记录。文章类型按发表版首页记录。D13 首页为 Articles，审稿信中曾用 Letter。研究设计是维护者的简述。

页码以整份 PDF 为准，正文与审稿文件分别从 1 开始。先看文件的版本和发言人，再把意见和答复配对。很多文件集中列出所有版本的评议后才列答复，因此后续评议的页码可能更小。D04 第 21、63、73 页是分隔页，D08 第 41 页为空白，D09 第 17 页和 D13 第 50 页只有短文本或页尾信息。这些低文本页已渲染检查。

### 数据字段

[结构化主文件](cases.json) 含主题表、反馈分类表及 16 篇论文记录。每篇的 `sources` 保留审稿文件与发表版来源，`history` 是可见轮次及相关限制，`issues` 是争议列表。

数据格式第 2 版保留原有中文字段。说明文字的英文对应字段加 `_en` 后缀，如 `topics_en`、`feedback_types_en`、`study_en`、`history_en`、`text_en` 和 `strategies_en`。策略数组保持顺序一致。轮次、发言人和意见编号中含有中文时也要补英文。编号、正式题名、出版信息、链接、页码和原文检索短语由两版共用。

| 字段 | 解释 |
|---|---|
| `id`、`topic`、`title` | 论文内固定编号、主主题、查找标题。小数点后的数字是本库顺序 |
| `round`、`speaker`、`point` | 所选意见所在版本或轮次、发言人、可用时的点号。Q 编号可来自作者逐条回复 |
| `comment` | 对方明确表达的要求、建议或疑问的转述 |
| `claim`、`possible_concern`、`first_check` | 供核查的判断、可能的意图和建议先找的证据。均为归纳，不能当作原稿陈述或审稿人原话 |
| `response`、`strategies` | 当次回复的转述，以及维护者对整条处理过程的分类。后者可能包含后续轮次采取的行动 |
| `feedback_type`、`feedback` | 后续评价类别和转述。后续作者答复记为 `reply`，再后的可定位评价记为 `last`。缺失时不推断已解决 |
| `publication` | 发表版能核到的相关事实。附加位置记为 `also`。突出标记 `partial` 表示有明确的补件或版本对应关系未能确认 |
| `remaining` | 尚需留意的解释、证据边界或迁移时的风险。属于维护者判断 |

带出处的字段包含 PDF 页码 `pages`、短语 `phrase`，并在适用时给出转述 `text`。短语用于定位，大小写、标点和连字符可能随提取器而异。页段表示一处或一组紧密相关的段落，短语只需在该段内命中。读原文时还要辨别复述的审稿意见与作者自己的回答。

同一争议在答复后出现明确延续时记为 `followup`。针对该项的评价记为 `specific`，不保证是无条件赞成。只有整轮反馈时记为 `general`。同一人转向另一个相关问题记为 `related`。另一人提出相关问题记为 `cross_reviewer`。本条未配到后续时记为 `unknown`。同一轮的编辑决定不代替逐项反馈。

### 如何复查

在项目根目录运行。第一条根据结构化记录重新计算页面内容，逐字节核对自动生成的页面。第二条还需 Python 环境已安装 `pypdfium2`，会核实 32 份开发组 PDF 的路径、大小、页数及各处定位短语。两条命令均不会改动文件。

```sh
python3 knowledge/build.py --check
python3 knowledge/build.py --check --pdf
```

修订时编辑 `cases.json` 的相应记录，两种语言同步修改。运行 `python3 knowledge/build.py --pdf` 可重新生成案例页、索引与追问对照。再运行 `python3 scripts/build_skill.py --write-index` 更新技能来源索引。首页、处理情境和本说明由维护者撰写，若改动分组、数量或证据，需同步复核。[运行案例清单](runtime_cases.json)目前选入 16 篇，每篇 4 条。额外的论文和争议须另行选入。转入文件、待选记录与测试材料留在[本地语料库](../corpus/README.md#中文)。

定位核验检查路径、大小和选定段落，不等于逐字节验证。它无法判断归纳是否正确，不能代替人工对照原文复读两版归纳，也不能确认仓库代码可运行、独立补充材料齐全或作者在某次修回确实完成了改动。

### 面向后续开发

仓库中的案例页直接链接公开文件，页码沿用原件顺序。若本机已有开发组的 32 份 PDF，可加 `--local-links` 生成 `knowledge/offline/` 下的本地副本。这些副本链接本机材料，由 Git 忽略。加 `--check --local-links` 可同时检查两套页面。默认构建和仓库检查均无需下载论文。

- 用于初次解读时，先保留当轮可见的意见及作者实际提供的稿件内容。参考案例中的后轮反馈只能启发条件式问题。不能把已知的历史追问冒充当前审稿人的明示要求。
- 这 16 篇已经用于发现和归纳规则。基于它们重写题目可做开发自检，不能作为独立测试。后续盲测须另行准备输入，并隐藏论文身份、后续意见、历史回复和终稿线索。
- 本目录为本地开发资料。公开发布前须核对具体文件的署名、许可与可分享范围。原始 PDF 和大段原文未复制进案例库。
