"""Build the portable source index or a clean, local Academic Response ZIP. / 生成技能来源索引或本地 ZIP 包。"""
import argparse
import io
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "academic-response"
INDEX = SKILL / "references" / "sources.md"
TOPICS = dict(zip("ABCDEFG", (
    "measurement", "comparison", "statistics", "generalization",
    "bias", "claims", "verification",
)))
GUIDES = (*TOPICS.values(), "reply", "decision", "followups", "sources")
HELPERS = ("scripts/docx_evidence.py", "scripts/percentage_counts.py")
FILES = ("SKILL.md", "agents/openai.yaml") + tuple(f"references/{name}.md" for name in GUIDES) + HELPERS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pages(anchor):
    return anchor["pages"].replace("-", "–")


def sources(data):
    lines = [
        "# Sources for the development cases / 公开案例出处", "",
        "Look up a case by ID only when tracing evidence. Each entry summarizes one issue in both languages. "
        "The decimal suffix gives its order in this library. Links open the paper and the public review record. "
        "Count from the first page of each PDF. Review pages follow the comment, reply, feedback, next reply "
        "and later feedback where available. Page numbers may run backward in files that group all reports before replies. "
        "Missing feedback leaves the outcome open. Publication pages locate related text. Partial checks flag "
        "unverified separate supplements or figure moves.", "",
        "仅在追溯案例时按编号查找。每项是维护者对一处争议的双语归纳。编号的小数部分为本库顺序。"
        "链接分别打开论文与公开审稿文件，页码从各自 PDF 首页计起。"
        "审稿栏依次列意见、答复、后续评价、再答和更晚反馈的可见页码。"
        "有些 PDF 集中列完评议才列作者答复，页码可能回到前面。后续未知不代表解决。"
        "发表版仅定位相关内容，未核实的独立补件或移图对应关系标为部分。", "",
        "The 16 papers contribute four issues each, mostly in natural sciences and medicine. They cannot establish "
        "an effect on acceptance rates. The earlier measurement example 001 is separate.", "",
        "16 篇论文，每篇选 4 个争议。题材集中于自然科学和医学。案例不能证明某种回复提高接收率。"
        "测量专题另列的早期案例 001 不计入这 16 篇。",
    ]
    for p in data["papers"]:
        url = p["sources"]["peer_review"]["url"]
        require(url.startswith("https://") and "test/" not in url, p["code"])
        lines += ["", "## " + p["code"], "",
                  f"{p['journal']} · {p['date'][:4]} · [{p['title']}](https://doi.org/{p['doi']}) · [Peer review / 公开审稿文件]({url})",
                  "", "| Issue / 案例与问题 | Review pages / 审稿页序 | Feedback / 答复后的反馈 | Paper pages / 发表版页 |", "|---|---|---|---|"]
        for q in p["issues"]:
            fb = q["feedback"]
            refs = [q["comment"], q["response"]]
            if fb:
                refs.append(fb)
                refs.extend(fb[k] for k in ("reply", "last") if k in fb)
            page_chain = " → ".join(map(pages, refs))
            publication = q["publication"]
            where = "Unlocated / 未定位"
            if publication:
                where = pages(publication)
                if "also" in publication:
                    bounds = list(map(int, publication["pages"].split("-")))
                    extra = list(map(int, publication["also"]["pages"].split("-")))
                    if extra[0] < bounds[0] or extra[-1] > bounds[-1]:
                        where += ", " + pages(publication["also"])
                if publication.get("partial"):
                    where += " (partial / 部分)"
            key = q["feedback_type"]
            status = data["feedback_types_en"][key] + " / " + data["feedback_types"][key]
            lines.append(f"| {q['id']}　{q['title_en']} / {q['title']} | {page_chain} | {status} | {where} |")
    return "\n".join(lines) + "\n"


def verify(data, expected):
    require(INDEX.read_text(encoding="utf-8") == expected, "Outdated sources.md. Run with --write-index / 请使用 --write-index 更新来源")
    issues = {q["id"]: q for p in data["papers"] for q in p["issues"]}
    require(len(issues) == 64, "Unexpected development issue set / 开发争议集合不符")
    for topic, name in TOPICS.items():
        body = (SKILL / "references" / (name + ".md")).read_text(encoding="utf-8")
        cited = set(re.findall(r"D\d+\.\d+(?!\d)", body))
        assigned = {key for key, q in issues.items() if q["topic"] == topic}
        require(assigned <= cited <= set(issues), (name, assigned - cited, cited - set(issues)))
    followups = (INDEX.parent / "followups.md").read_text(encoding="utf-8")
    examples = set(re.findall(r"D\d+\.\d+(?!\d)", followups))
    require(examples and examples <= set(issues), "Unknown follow-up case / 未知复审案例")
    require({issues[x]["feedback_type"] for x in examples} == {"followup", "specific"},
            "Follow-up guide needs documented follow-ups and issue-specific feedback / 复审指南需同时包含追问和单项评价")
    decision = (INDEX.parent / "decision.md").read_text(encoding="utf-8")
    unknown = set(re.findall(r"D\d+\.\d+(?!\d)", decision)) - set(issues)
    require(not unknown, f"Unknown decision case / 未知决策案例 {sorted(unknown)}")
    paths = {SKILL / f for f in FILES}
    linked = set()
    helper_links = set()
    for path in paths:
        require(path.is_file() and path.resolve() == path, path)
        text = path.read_text(encoding="utf-8")
        require(not any(s in text for s in ("/Users/", "materials/", "/private/tmp/", "../knowledge/")), path)
        if path.suffix != ".md":
            continue
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if link.startswith("https://"):
                continue
            name = link.split("#")[0]
            target = (path.parent / name).resolve() if name else path
            require(target in paths, (path, link))
            if target.suffix == ".py":
                helper_links.add(target)
            if path.name == "SKILL.md":
                linked.add(target)
    require(set(INDEX.parent / (n + ".md") for n in GUIDES) <= linked,
            "A reference is missing from the skill entry point / 技能入口缺少参考链接")
    require({SKILL / name for name in HELPERS} <= helper_links,
            "Missing link to a runtime helper / 缺少工具使用入口")


def pack(target):
    require(target.suffix == ".zip", "Use a ZIP destination / 请指定 ZIP 文件")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as z:
        for name in FILES:
            info = ZipInfo("academic-response/" + name)
            info.external_attr = 0o100644 << 16
            z.writestr(info, (SKILL / name).read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(buffer) as z:
        require(z.testzip() is None, "ZIP failed integrity check / ZIP 完整性检查失败")
        for f in FILES:
            require(z.read("academic-response/" + f) == (SKILL / f).read_bytes(), f)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        require(target.read_bytes() == buffer.getvalue(), "Choose a new path for a different build / 构建内容不同，请另选路径")
    else:
        target.write_bytes(buffer.getvalue())
    print(target, len(FILES), "files / 文件")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-index", action="store_true", help="Regenerate references/sources.md / 重新生成来源索引")
    parser.add_argument("--zip", type=Path, help="Create a local ZIP of runtime files only / 仅打包技能运行文件")
    args = parser.parse_args()
    data = json.loads((ROOT / "knowledge" / "cases.json").read_text(encoding="utf-8"))
    require([p["code"] for p in data["papers"]] == [f"D{i:02d}" for i in range(1, 17)],
            "Expected D01–D16 / 需要 D01 至 D16")
    current = sources(data)
    if args.write_index:
        INDEX.write_text(current, encoding="utf-8")
    verify(data, current)
    print("References and development IDs verified / 参考链接与开发编号已核对")
    if args.zip:
        pack(args.zip)


if __name__ == "__main__":
    main()
