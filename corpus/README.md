# Offline review corpus / 本地审稿语料库

[English](#english) · [中文](#中文)

## English

[Project](../README.md#english) · [Case fields](../knowledge/maintenance.md#english)

The portable skill works without the corpus. The procedure below is for maintainers of a dated local transfer with a catalog and a prior inventory. Keep the inbox, assignments, contacts, working text, summaries and originals outside version control. No network is needed. For this route use the modules below. The historical database commands have different content identification and allocation rules and must stay separate.

### Reconcile the metadata before opening a document

Use Python 3.9 or newer at the project root, with `openpyxl` for the workbook and `pypdfium2` for PDFs. For a new collection prepare a separate private working directory. Preserve earlier records and pending items. The layout for the two-file transfer is shown below. Filenames inside the batch use the DOI with its slash replaced by an underscore.

```text
corpus-local/
  reports/inventory.csv
  00_语料索引/语料清单.xlsx
  00_语料索引/数据/待复核.csv
  00_语料索引/数据/文件路径.csv
  inbox/batch-example/catalog.csv
  inbox/batch-example/by_doi/10.9999_example/publication.pdf
  inbox/batch-example/by_doi/10.9999_example/peer_review.pdf
```

- Use unique lowercase DOIs. The workbook has `本地语料`, `待复核` and `原表未到` sheets with headers in row 7. Each needs `DOI`. The local sheet also needs `期刊`, `文章名称`, `原表对照` and `配对情况`. Only `已配对` is a usable pair. Missing records remain outside the available set.
- Inventory fields include `doi,title,pmcid,cohort,blocked`. Include known article families or versions in `family,parent_doi,family_doi,version_of`. The alerts file uses `doi,reason`. The file list uses `doi,role,project_path,bytes` with project-relative paths. Keep both the baseline and the current metadata. Record missing, malformed, related and previously read records separately.
- Catalog fields include `doi,title,journal,article_type,published_online,pmcid,source_group,note` plus `publication_path,publication_bytes,peer_review_path,peer_review_bytes`. Use batch-relative paths. A review may be a DOCX. A new layout or separate response files need a separate adapter. Never silently drop a file or infer its round from its name.

These example dates are inclusive. Choose dates and grouping before reading any new material. The plan checks paths and sizes only. It cannot detect an equal-size substitution or establish byte-for-byte identity. It checks identities separately by DOI, available PMCIDs, sufficiently long normalized titles and recorded family associations. These checks can miss undeclared relationships.

```sh
work=corpus-local/run-example
python3 -B -m corpus.transfer plan --batch batch-example --start 2022-01-01 --end 2026-12-31 --out "$work"
```

To check an existing listed transfer after a move, use `python3 -B -m corpus.transfer check --out "$work"`. It reads the plan and file metadata only. It does not discover unlisted files or inspect documents. The historical command rejects workspaces with this layout.

### Freeze and record access

The plan sets aside about one in five eligible cases by taking evenly spaced positions in each journal ordered by date and DOI. Reconcile prior program probes, readers, strategy development and tuning separately. Check both groups’ exclusions and conflicts. Preserve the original group and ordinal. An automated metadata probe is contact. A case that has already informed development cannot serve as independent evidence.

Use a separate, jointly agreed `freeze.json` in the work directory. The batch name must match `plan.json`. Its state is `jointly_frozen` and `approvals` records both `skill` and `collection` as true only after actual agreement. The complete `records` list contains `doi,ordinal,group,use,owner,reserved_by,review_label`. Assign each development row to one owner only. A selected row requires original group and use `development`, no prior curated record, an empty reservation list and no conflicting reservation flags. Keep nondevelopment uses as `reserved`, `quarantine` or `excluded`. Development readers never unlock a validation set.

```sh
lock="$work/freeze.json"
python3 -B -m corpus.transfer screen --out "$work" --freeze "$lock" --owner skill --workers 2
python3 -B -m corpus.pairing --folder "$work" --freeze "$lock" --owner skill --output "$work/pairs"
python3 -B -m corpus.publication_check --folder "$work" --freeze "$lock" --owner skill --output "$work/published"
```

Screening records an attempt before opening a paper. It checks the article DOI on its first page and extracts review pages or Word paragraphs. Low text, identity problems, failed attempts and interrupted records require a separate decision. Rerunning screening skips any recorded attempt. An optional positive `--limit` caps new screening jobs. Complete screening before full pairing. Pairing and publication lookup use new output directories and only the labels `标题匹配` or `有审稿标识`. The publication step accepts a positive `--limit` on its assigned list and recomputes the pairing from the screened record. It produces coordinates and flags without exporting the article text.

### Account for every source before selecting evidence

Keep full publisher rights notices as `notice` and check mixed boundaries flagged by `notice_overlap`. Read genuine requests about data or code licensing separately. A salutation cannot establish authorship. Look for independent production instructions before attributing a letter to the editor and keep the following reviewer comments.

Both commands write `review-inventory/NNNN.json` for every eligible, readable review, even with zero candidate pairs or a failed publication lookup. Keep the later check-only rosters and progress file with the working directory. The readers apply those exclusions before opening the screened text. The original `candidates` column and top-level `links` remain a narrower search for historical comparisons.

Review the ordered `sections` from the first source to the last. `units` contains reviewer, editor and unassigned fragments. `author_units` preserves the reply side. Recheck `attributed_pending` for missing originals or paraphrases and `low_text` against the physical pages. A unit uses zero-based, half-open character positions in normalized pages joined by a newline. Subtract the corresponding `page_starts` value for the local offset. The link's `units` are zero-based indexes. Shared wording, adjacent responses and publication matches are reading leads only.

For each speaker and round, inspect numbered, unnumbered and compound requests and check for gaps. Preserve later repetitions. Distinguish commentary from requests. Record a supported response, an evidence gap or a reason for excluding a passage. A long answer, a match to a check or an empty queue of matches cannot establish coverage. Leave the source review open until a reader has accounted for the whole letter.

If an author gives an answer without a label, `reading_windows` points to the text between the quotation and the next detected boundary. Check that it is the author's answer before linking it. These windows do not increase reply counts.

### Turn a lead into advice

1. Use `coverage.csv` and `publication-check.csv` for discovery. Positions are one-based physical pages or paragraphs with zero-based offsets in normalized text. Automatic boundaries, shared words and possible reference titles are leads. Shared-phrase lookup skips recognized standard rights notices and preserves original word offsets. Unrecognized fragments, bibliography entries and repeated headers can still produce false matches. Inspect speaker, round, exclusions, the next request and any intervening decision. Check figures visually where text is insufficient.
2. Read the actual concern and the author’s answer, then inspect the relevant passage in the published version. Preserve exact short anchors locally. Distinguish the original from a quotation. Record the proposed action, evidence, applicable conditions, unresolved risk, counterexample and a new draft. Mark a response as supported, limited in scope or held for verification. Record specific feedback, follow-up, general remarks and unobserved outcomes separately.
3. Compare different papers that would prompt opposite responses to similar wording. State the smallest check that changes the advice and the boundary beyond which it no longer applies. Never infer policy, approval or effectiveness from publication. Count assigned papers, attempts, readable texts, model or human contact, unique papers with analysis, individual issues, unresolved items and evaluation denominators separately.

### Before distribution

Keep only approved bilingual summaries and general guidance in the skill. Check the [runtime selection](../knowledge/runtime_cases.json) separately. The repository check runs all four test modules and compares all distribution files against the local database and transfer metadata when present. `--require-private` stops release checks if private inputs are unavailable. Use `--transfer PLAN FREEZE CATALOG` for a different batch. The local screen checks identifiers, encoded and filename variants and sufficiently long titles. The only documentation exception is the approved development example at the exact PDF link, page, count and path. A reservation overrides it. Review the text for paraphrases. Keep private records off public runners.

```sh
python3 -B -m unittest corpus.test_transfer corpus.test_release corpus.test_corpus corpus.test_disciplines
python3 -B scripts/check_repo.py --require-private
```

## 中文

[项目首页](../README.md#中文) · [案例字段](../knowledge/maintenance.md#中文)

作者使用技能无需安装语料库。以下供维护者处理有当前目录和历史清单的整批本地移库。原件、转入目录、分配表、接触记录、工作文本和内部总结均不进入版本库。处理无需网络。请使用下列模块。历史数据库命令采用不同的内容识别和分组规则，必须分开。

### 打开材料前先核元数据

在项目根目录使用 Python 3.9 或以上版本，工作簿需 `openpyxl`，PDF 需 `pypdfium2`。每批新资料使用单独的私有工作目录，保留旧记录和待核项。两件配对移库的结构如下，批次内每篇目录用下划线替换 DOI 中的斜杠。

```text
corpus-local/
  reports/inventory.csv
  00_语料索引/语料清单.xlsx
  00_语料索引/数据/待复核.csv
  00_语料索引/数据/文件路径.csv
  inbox/batch-example/catalog.csv
  inbox/batch-example/by_doi/10.9999_example/publication.pdf
  inbox/batch-example/by_doi/10.9999_example/peer_review.pdf
```

- 使用唯一的小写 DOI。工作簿包含 `本地语料`、`待复核` 和 `原表未到` 三张工作表，第 7 行为表头，均需 `DOI`。本地表另需 `期刊`、`文章名称`、`原表对照` 及 `配对情况`。只有 `已配对` 才可继续确认可用性。未到项留在可用范围外。
- 历史清单包含 `doi,title,pmcid,cohort,blocked`。已知关联或版本写入 `family,parent_doi,family_doi,version_of`。待复核表用 `doi,reason`。文件表用 `doi,role,project_path,bytes`，路径相对项目根目录。保留历史及当前元数据，分别登记缺失、异常、关联和既往阅读。
- 批次目录含 `doi,title,journal,article_type,published_online,pmcid,source_group,note` 以及 `publication_path,publication_bytes,peer_review_path,peer_review_bytes`，路径相对批次目录。审稿件可以是 DOCX。其他版式及单独成件的回信需要另作适配，不可静默丢弃文件或按文件名推测轮次。

下例包括起止日。日期与分组在阅读前确定。文件只核路径和大小，不能识别同路径等长替换，不等于逐字节验证。身份另核 DOI、可用 PMCID、有足够长度的规范化题名与已登记的家族关系。未登记的关联仍可能漏过。

```sh
work=corpus-local/run-example
python3 -B -m corpus.transfer plan --batch batch-example --start 2022-01-01 --end 2026-12-31 --out "$work"
```

移库后如需核对已有文件清单，运行 `python3 -B -m corpus.transfer check --out "$work"`。只读取计划和文件元数据，不发现清单外文件，也不查看原文。历史命令遇到这类目录会停止。

### 冻结名单并登记接触

计划按期刊分组，以日期与 DOI 排序，等距取约五分之一可分配案例作为预留。程序探测、阅读者、策略开发及调参分别登记。合并两方排除记录，核对冲突，保留原分组和序号。程序元数据探测属于接触。已用于开发的案例不得充当独立检验。

在工作目录另存共同确认的 `freeze.json`。批次名与 `plan.json` 一致。状态用 `jointly_frozen`，仅在实际达成一致后将 `approvals` 中的 `skill`、`collection` 均记为真。`records` 全表含 `doi,ordinal,group,use,owner,reserved_by,review_label`。每条开发记录只分给一方。可读取项的原分组与用途均为 `development`，不得有先前精选编号，预留列表须为空，无冲突预留字段。其余用途保留为 `reserved`、`quarantine` 或 `excluded`。开发流程不能解锁评测组。

```sh
lock="$work/freeze.json"
python3 -B -m corpus.transfer screen --out "$work" --freeze "$lock" --owner skill --workers 2
python3 -B -m corpus.pairing --folder "$work" --freeze "$lock" --owner skill --output "$work/pairs"
python3 -B -m corpus.publication_check --folder "$work" --freeze "$lock" --owner skill --output "$work/published"
```

机筛在打开文章前记录尝试。先查论文首页 DOI，再提取审稿页或 Word 段落。低文字量、身份问题、失败和中断分别复核。重启会跳过已登记的尝试，`--limit` 为可选正数，限制新增机筛任务。整批配对前先完成机筛。配对和发表版查找各用新目录，仅接受 `标题匹配` 或 `有审稿标识` 两类。发表版查找可用正数 `--limit` 限制名单范围，从机筛记录重新定位配对，输出位置与提示，不导出论文原文。

### 先逐项登记，再选取证据

完整的出版许可声明标为 `notice`。遇到 `notice_overlap`，核实混排边界并保留相邻原问。对数据或代码授权的实际质疑仍须回应。称呼不足以确定发言人，要结合排版、校样等独立提示识别编辑信，并保留随后的审稿意见。

两条命令都为每篇合格、可读的审稿件生成 `review-inventory/NNNN.json`。没有候选配对或发表稿查找失败，也保留清单。工作目录须保留后续划出的专用检查名单和进度表，程序在打开机筛文本前排除这些记录。原 `candidates` 列与顶层 `links` 仅用于对照旧版范围较窄的检索。

按 `sections` 的原始顺序从头核到尾。`units` 保存审稿人、编辑和归属未明的片段。`author_units` 单列回信。另查 `attributed_pending` 中可能缺少原文的转述，回看 `low_text` 标记的实体页。片段按规范化文本的位置记录，页间一个换行，字符从零开始，左闭右开。减去对应的 `page_starts` 值即页内偏移。配对记录的 `units` 是从零开始的片段序号。重合措辞、紧邻答复及发表位置都只是阅读线索。

逐轮逐人检查有编号、无编号和一条多问的意见，核对跳号，保留后续追问。分开记录评价与要求，逐项写明有依据的回答、证据缺口或排除该段的理由。回复很长、命中某条核查要点、匹配队列已空，都不能证明已经答全。经读者对全信逐项核对后，方可结束复核。

如作者直接回答而没有另写标题，`reading_windows` 可定位到引文结束至下一处已识别边界之间的文字。核实确为作者答复后再建立对应关系。该范围不计入已找到的答复线索数。

### 从线索到回应建议

1. 从 `coverage.csv` 和 `publication-check.csv` 找线索。物理页或段号从 1 开始，规范化文本的页内偏移从 0 开始。自动边界、重复字句和疑似文献题名仅供定位。重合短语查找会跳过识别出的通用许可声明并保留原词序偏移。残缺声明、文后书目与重复页眉仍可能误中。核对发言人、轮次、排除情形、下一条要求和中间决定信。文字不足时目视核图。
2. 阅读实际问题和作者答复，再对照相关发表段落。本地保留短原文锚点，标明原件还是转述。记录行动、证据、适用条件、遗留风险、反例与重新拟写的答复。区分可直接回答、须限定和暂缓核实。另记具体反馈、追问、总体评价或尚未观察到后续。
3. 把相似问法却应当给出不同答案的论文放在一起，指出会改变建议的最小核查和不能套用的边界。发表本身不能证明期刊政策、编辑许可或回复效果。分配、尝试、可读文本、模型或人接触、实际分析篇数、问题数、待核项和评测分母分别统计。

### 分发之前

技能只收获准的双语摘要与通用指引。另核[运行案例清单](../knowledge/runtime_cases.json)。常规检查运行四组测试，本地资料齐全时会对所有拟发行文件自动核对本机保留名单与转入身份元数据。分发前用 `--require-private`，私有核查资料缺失时会停止。其他批次可指定 `--transfer PLAN FREEZE CATALOG`。检查包括标识符、编码和文件名形式以及较长题名。说明文档只有获准的开发示例能按指定 PDF 链接、页码、次数和文件路径放行，保留名单优先。改写仍须人工复读。不要将私有记录上传至公开测试环境。

```sh
python3 -B -m unittest corpus.test_transfer corpus.test_release corpus.test_corpus corpus.test_disciplines
python3 -B scripts/check_repo.py --require-private
```
