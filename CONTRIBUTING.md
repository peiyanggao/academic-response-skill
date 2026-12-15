# Contributing and reviewing changes / 开发与复核

[English](#english) · [中文](#中文)

## English

[Project home](README.md#english) · [Validation](docs/validation.md#english) · [Fields and sources](knowledge/maintenance.md#english)

### Language policy for GitHub

Write all explanatory text on GitHub in English and Chinese. Keep the two versions together and update them in the same change. This includes the repository description, documentation, skill instructions, case summaries, templates, workflow labels, commit messages, pull requests, issues and release notes. Keep commands, identifiers, official titles and verbatim search fragments intact. Check numbers, evidence limits, links and revision status in both languages. Use matching paragraphs, headings, lists and tables under `## English` and `## 中文`. GitHub Actions also checks the pull request title and body for both languages.

### Make a change

1. Create a short, descriptive branch from `main`. Use a fictional or de-identified example to show what the current answer misses and what source evidence would change the advice.
2. Edit the [skill guide](academic-response/SKILL.md#english) or the most relevant reference. For a case, change the [structured source](knowledge/cases.json) first, then regenerate the derived pages.
3. Compare an example and a counterexample. Try “the results were not supplied” and “the author confirms the analysis was never done.” Check that the English reply preserves the distinction.
4. Inspect the staged files and push the branch. Explain the evidence, observed behavior and open questions in a pull request. Pushes to `main` and pull requests targeting it run the same offline check.

```sh
git switch -c improve/evidence-check
# Stage the files you changed. / 完成修改后，按实际变更选择文件
git add -- academic-response/references/reply.md
git diff --cached --stat
git diff --cached --check
python3 -B scripts/check_repo.py --staged
```

The default `python3 -B scripts/check_repo.py` checks tracked files and new, unignored files in the working directory. With `--staged` it reads each file from the Git index. It checks local links, language sections, generated case pages and the skill archive in a temporary directory.
The check compares each ZIP entry with its source. In disposable copies it adds an invalid case ID to the follow-up and decision guides in turn, then tries to replace the ZIP with different contents. All three builds must stop and preserve the original ZIP.
The same check runs `scripts/test_runtime.py` against the two helpers extracted from the new ZIP. Run `python3 -B scripts/test_runtime.py` for just the working-tree tests. They use generated Word markup and integer counts to check revision handling, table positions, rounding boundaries and invalid inputs. The temporary files are removed afterward. Check translation accuracy, scientific judgments and external link availability separately.

### Update cases and sources

```sh
python3 -B knowledge/build.py
python3 -B scripts/build_skill.py --write-index
python3 -B scripts/check_repo.py
```

Validation expects D01 through D16 with four issues per paper. To expand the library, update the ranges, topic coverage and material boundaries together and check for holdout leakage. If you have the 32 development PDFs and `pypdfium2`, you can also run `python3 -B knowledge/build.py --pdf --local-links`. This checks hashes, pages and search phrases and generates untracked copies in `knowledge/offline/`.

When changing the [follow-up guide](academic-response/references/followups.md#english), compare every example with the original feedback. Include both continued questioning by the same reviewer and explicit acceptance of an individual response. Checks flag unknown IDs and missing categories. Review the wording manually, paying particular attention to other reviewers, general approval and silence.

### Before each commit

- `.gitignore` allows only selected paths. Review it when adding folders or file types. Never force-add research materials. Check for unpublished work, identifying information, credentials and blinded evaluation content. Automatic checks cover only some common risks.
- Once unblinded, a question can only be reused for regression checks. Formal evaluation requires fresh material kept out of development. Fix the versions, information visible in each round, rubric and grouping in advance. Share only necessary summaries here.
- Two tags preserve the runtime source and build inputs recovered from frozen packages. Development workflow files came later. Compare the skills with `git diff v0.1-pilot v0.2-validation -- academic-response`. Leave existing tags in place.
- Use a new output name, such as `python3 -B scripts/build_skill.py --zip dist/academic-response-dev.zip`. Keep ZIPs local. Repository checks do not publish releases or upload papers or model conversations.

### Reviewing the next version

- Can authors find the specific files and fields that change the advice? Record separately what to inspect and what they must supply to the model.
- Does the letter accurately distinguish completed, unperformed and unconfirmed work? Does it answer every direct question?
- Use fresh cases with actual next-round feedback. Lock predictions before reading the later letters. Record missing follow-up as unknown.
  Report correct direction and specific follow-up content separately.
- If the first round selects evidence, provide only what was selected in the next round. Report results after a common author confirmation separately. Limit conclusions to the material and review conditions used.

## 中文

[返回项目](README.md#中文) · [验证记录](docs/validation.md#中文) · [数据字段与来源](knowledge/maintenance.md#中文)

### GitHub 双语要求

上传到 GitHub 的所有说明文字都须提供英文和中文，两种语言放在一起并同步更新。范围包括仓库简介、文档、技能说明、案例归纳、模板、工作流名称、提交说明、拉取请求、议题和发布说明。命令、标识符、正式题名和原文检索短语保持原样。两版都要核对数字、证据边界、链接和修订状态。在 `## English` 和 `## 中文` 下保持段落、标题、列表和表格对应。GitHub Actions 也会检查拉取请求的标题和正文有无两种语言。

### 一次修改的流程

1. 从 `main` 建立一个描述问题的短分支。用一条虚构或脱敏的例子写明当前回答遗漏了什么，哪一段真实材料能改变建议。
2. 修改 [技能入口](academic-response/SKILL.md#中文) 或最相关的参考。若要改变案例，先改 [结构化主文件](knowledge/cases.json)，再生成派生页面。
3. 对照一个正例和一个反例。比如先试“没有提供分析结果”，再试“作者明确确认没有分析”。检查英文回信是否保留了差别。
4. 检查暂存清单，推送分支，以拉取请求说明证据、实际行为和仍待验证的判断。主分支和面向主分支的拉取请求都会触发同一项离线检查。

```sh
git switch -c improve/evidence-check
# Stage the files you changed. / 完成修改后，按实际变更选择文件
git add -- academic-response/references/reply.md
git diff --cached --stat
git diff --cached --check
python3 -B scripts/check_repo.py --staged
```

普通的 `python3 -B scripts/check_repo.py` 会检查工作目录中已跟踪和未忽略的新文件。`--staged` 从 Git 暂存区逐个读取文件，在临时目录中验证相对链接、双语分区、知识库派生页和技能包。检查程序逐个比对 ZIP 文件和技能目录，还会在临时副本中分别给复审指南和决策指南加入无效案例编号，并尝试用改动后的内容覆盖原包。三次构建都应停止并保留原包。
同一次检查还会从新 ZIP 中取出两个工具并运行 `scripts/test_runtime.py`。若只想检查工作目录的工具，运行 `python3 -B scripts/test_runtime.py` 即可。测试用程序生成的 Word 标记和整数计数核对修订、表格位置、舍入边界及无效输入。检查结束后临时文件自动移除。译文准确性、学术判断和外部链接的在线可用性仍需另行核对。

### 更新案例与来源

```sh
python3 -B knowledge/build.py
python3 -B scripts/build_skill.py --write-index
python3 -B scripts/check_repo.py
```

目前校验程序固定检查 D01 至 D16，每篇 4 条。需要扩库时同步更新条目范围、专题覆盖和材料边界，并核对是否混入留出集。已有 32 份开发组 PDF 和 `pypdfium2` 的本机可另运行 `python3 -B knowledge/build.py --pdf --local-links`。它会核对文件摘要、页码和短语，并额外生成不提交的 `knowledge/offline/`。

修订[复审追问指南](academic-response/references/followups.md#中文)时，逐条对照原始反馈。保留同一审稿人继续追问和明确认可单项处理的两类例子。检查程序会发现未知案例编号和缺少某类例子的情况。仍需人工检查具体文字是否符合原意，尤其注意其余审稿人、整轮肯定和未再提及的情形。

### 每次提交前

- `.gitignore` 仅放行指定路径。新增目录或文件类型时检查规则，不要强制加入研究资料。核对新文件是否含有未发表内容、作者身份、密钥或盲测材料。自动检查只覆盖部分常见风险。
- 题目一旦揭盲，后续重用只能标为回归检查。正式验证使用未参与开发的新材料，预先固定版本、每轮可见信息、评分标准和分组方式。这里只同步必要的汇总。
- 两个标签保存从冻结包复原的运行源码和构建输入。开发流程文件在后续提交中加入。想比较技能变化，可运行 `git diff v0.1-pilot v0.2-validation -- academic-response`。不要移动已有标签来覆盖新版本。
- 生成开发包时使用新的输出名，如 `python3 -B scripts/build_skill.py --zip dist/academic-response-dev.zip`。ZIP 无需提交。仓库中的自动检查不创建发布、不上传论文或模型对话。

### 复核新版本时

- 作者能否找到改变判断的具体文件和字段。分开记录“指出该查什么”和“必须向模型提供什么”。
- 对已完成、未做和暂时无法确认的工作，回信是否准确，是否漏答了直接问题。
- 用有真实下一轮回复的新材料先预测追问，锁定答案后再看历史来信。未见后续记录时保留未知。分别报告方向判断与实际追问内容的命中情况。
- 若首轮需要选取证据，下一步只返还实际选中的内容。若作者又提供统一的新确认，单列此时的结果。把结论限定在该批材料和实际使用的评阅条件内。
