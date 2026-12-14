# 开发与复核

[返回项目](README.md) · [验证记录](docs/validation.md) · [数据字段与来源](knowledge/maintenance.md)

## 一次修改的流程

1. 从 `main` 建立一个描述问题的短分支。用一条虚构或脱敏的例子写明当前回答遗漏了什么，哪一段真实材料能改变建议。
2. 修改 [技能入口](academic-response/SKILL.md) 或最相关的参考。若要改变案例，先改 [结构化主文件](knowledge/cases.json)，再生成派生页面。
3. 对照一个正例和一个反例。比如先试“没有提供分析结果”，再试“作者明确确认没有分析”。检查英文回信是否保留了差别。
4. 检查暂存清单，推送分支，以拉取请求说明证据、实际行为和仍待验证的判断。主分支和面向主分支的拉取请求都会触发同一项离线检查。

```sh
git switch -c improve/evidence-check
# 完成修改后，按实际变更选择文件
git add -- academic-response/references/reply.md
git diff --cached --stat
git diff --cached --check
python3 -B scripts/check_repo.py --staged
```

普通的 `python3 -B scripts/check_repo.py` 会检查工作目录中已跟踪和未忽略的新文件。`--staged` 从 Git 暂存区逐个读取文件，在临时目录中验证相对链接、知识库派生页和技能包。检查程序逐个比对 ZIP 文件和技能目录，还会在临时副本中加入无效的复审案例编号、尝试用改动后的内容覆盖原包。两次构建都应停止并保留原包。检查结束后临时文件自动移除。该命令不检查外部链接的在线可用性，也不评价学术判断是否正确。

## 更新案例与来源

```sh
python3 -B knowledge/build.py
python3 -B scripts/build_skill.py --write-index
python3 -B scripts/check_repo.py
```

目前校验程序固定检查 D01 至 D16，每篇 4 条。需要扩库时同步更新条目范围、专题覆盖和材料边界，并核对是否混入留出集。已有 32 份开发组 PDF 和 `pypdfium2` 的本机可另运行 `python3 -B knowledge/build.py --pdf --local-links`。它会核对文件摘要、页码和短语，并额外生成不提交的 `knowledge/offline/`。

修订[复审追问指南](academic-response/references/followups.md)时，逐条对照原始反馈。保留同一审稿人继续追问和明确认可单项处理的两类例子。检查程序会发现未知案例编号和缺少某类例子的情况。仍需人工检查具体文字是否符合原意，尤其注意其余审稿人、整轮肯定和未再提及的情形。

## 每次提交前

- `.gitignore` 仅放行指定路径。新增目录或文件类型时检查规则，不要强制加入研究资料。核对新文件是否含有未发表内容、作者身份、密钥或盲测材料。自动检查只覆盖部分常见风险。
- 题目一旦揭盲，后续重用只能标为回归检查。正式验证使用未参与开发的新材料，预先固定版本、每轮可见信息、评分标准和分组方式。这里只同步必要的汇总。
- 两个标签保存从冻结包复原的运行源码和构建输入。开发流程文件在后续提交中加入。想比较技能变化，可运行 `git diff v0.1-pilot v0.2-validation -- academic-response`。不要移动已有标签来覆盖新版本。
- 生成开发包时使用新的输出名，如 `python3 -B scripts/build_skill.py --zip dist/academic-response-dev.zip`。ZIP 无需提交。仓库中的自动检查不创建发布、不上传论文或模型对话。

## 复核新版本时

- 作者能否找到改变判断的具体文件和字段。分开记录“指出该查什么”和“必须向模型提供什么”。
- 对已完成、未做和暂时无法确认的工作，回信是否准确，是否漏答了直接问题。
- 用有真实下一轮回复的新材料先预测追问，锁定答案后再看历史来信。未见后续记录时保留未知。分别报告方向判断与实际追问内容的命中情况。
- 若首轮需要选取证据，下一步只返还实际选中的内容。若作者又提供统一的新确认，单列此时的结果。把结论限定在该批材料和实际使用的评阅条件内。
