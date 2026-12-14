"""Build the portable source index or a clean, local Academic Response ZIP."""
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
GUIDES = (*TOPICS.values(), "reply", "followups", "sources")
FILES = ("SKILL.md", "agents/openai.yaml") + tuple(f"references/{name}.md" for name in GUIDES)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pages(anchor):
    return anchor["pages"].replace("-", "–")


def sources(data):
    lines = [
        "# 公开案例出处", "",
        "仅在追溯案例时按编号查找。每项是维护者对一处争议的中文归纳。编号的小数部分为本库顺序。"
        "链接分别打开论文与公开审稿文件，页码从各自 PDF 首页计起。"
        "审稿栏依次列意见、答复、后续评价、再答和更晚反馈的可见页码。"
        "有些 PDF 集中列完评议才列作者答复，页码可能回到前面。后续未知不代表解决。"
        "发表版仅定位相关内容，未核实的独立补件或移图对应关系标为部分。", "",
        "16 篇论文，每篇选 4 个争议。题材集中于自然科学和医学。案例不能证明某种回复提高接收率。"
        "测量专题另列的早期案例 001 不计入这 16 篇。",
    ]
    for p in data["papers"]:
        url = p["sources"]["peer_review"]["url"]
        require(url.startswith("https://") and "test/" not in url, p["code"])
        lines += ["", "## " + p["code"], "",
                  f"{p['journal']} · {p['date'][:4]} · [{p['title']}](https://doi.org/{p['doi']}) · [公开审稿文件]({url})",
                  "", "| 案例与问题 | 审稿页序 | 答复后的反馈 | 发表版页 |", "|---|---|---|---|"]
        for q in p["issues"]:
            fb = q["feedback"]
            refs = [q["comment"], q["response"]]
            if fb:
                refs.append(fb)
                refs.extend(fb[k] for k in ("reply", "last") if k in fb)
            page_chain = " → ".join(map(pages, refs))
            publication = q["publication"]
            where = "未定位"
            if publication:
                where = pages(publication)
                if "also" in publication:
                    bounds = list(map(int, publication["pages"].split("-")))
                    extra = list(map(int, publication["also"]["pages"].split("-")))
                    if extra[0] < bounds[0] or extra[-1] > bounds[-1]:
                        where += "、" + pages(publication["also"])
                if publication.get("partial"):
                    where += "（部分）"
            status = data["feedback_types"][q["feedback_type"]]
            lines.append(f"| {q['id']}　{q['title']} | {page_chain} | {status} | {where} |")
    return "\n".join(lines) + "\n"


def verify(data, expected):
    require(INDEX.read_text(encoding="utf-8") == expected, "Outdated sources.md. Run with --write-index")
    issues = {q["id"]: q for p in data["papers"] for q in p["issues"]}
    require(len(issues) == 64, "Unexpected development issue set")
    for topic, name in TOPICS.items():
        body = (SKILL / "references" / (name + ".md")).read_text(encoding="utf-8")
        cited = set(re.findall(r"D\d+\.\d+(?!\d)", body))
        assigned = {key for key, q in issues.items() if q["topic"] == topic}
        require(assigned <= cited <= set(issues), (name, assigned - cited, cited - set(issues)))
    followups = (INDEX.parent / "followups.md").read_text(encoding="utf-8")
    examples = set(re.findall(r"D\d+\.\d+(?!\d)", followups))
    require(examples and examples <= set(issues), "Unknown follow-up case")
    require({issues[x]["feedback_type"] for x in examples} == {"followup", "specific"},
            "Follow-up guide needs documented follow-ups and issue-specific feedback")
    paths = {SKILL / f for f in FILES}
    linked = set()
    for path in paths:
        require(path.is_file() and path.resolve() == path, path)
        text = path.read_text(encoding="utf-8")
        require(not any(s in text for s in ("/Users/", "materials/", "/private/tmp/", "../knowledge/")), path)
        if path.suffix != ".md":
            continue
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if link.startswith("https://"):
                continue
            target = (path.parent / link.split("#")[0]).resolve()
            require(target in paths, (path, link))
            if path.name == "SKILL.md":
                linked.add(target)
    require(set(INDEX.parent / (n + ".md") for n in GUIDES) <= linked,
            "A reference is missing from the skill entry point")


def pack(target):
    require(target.suffix == ".zip", "Use a ZIP destination")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as z:
        for name in FILES:
            info = ZipInfo("academic-response/" + name)
            info.external_attr = 0o100644 << 16
            z.writestr(info, (SKILL / name).read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(buffer) as z:
        require(z.testzip() is None, "ZIP failed integrity check")
        for f in FILES:
            require(z.read("academic-response/" + f) == (SKILL / f).read_bytes(), f)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        require(target.read_bytes() == buffer.getvalue(), "Choose a new path for a different build")
    else:
        target.write_bytes(buffer.getvalue())
    print(target, len(FILES), "files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-index", action="store_true", help="Regenerate references/sources.md")
    parser.add_argument("--zip", type=Path, help="Create a local ZIP of runtime files only")
    args = parser.parse_args()
    data = json.loads((ROOT / "knowledge" / "cases.json").read_text(encoding="utf-8"))
    require([p["code"] for p in data["papers"]] == [f"D{i:02d}" for i in range(1, 17)],
            "Expected D01–D16")
    current = sources(data)
    if args.write_index:
        INDEX.write_text(current, encoding="utf-8")
    verify(data, current)
    print("References and development IDs verified")
    if args.zip:
        pack(args.zip)


if __name__ == "__main__":
    main()
