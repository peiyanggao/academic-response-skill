"""Build the portable source index or a clean, local Academic Response ZIP. / 生成技能来源索引或本地 ZIP 包。"""
import argparse
import importlib.util
import io
import json
import re
import stat
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "academic-response"
VERSION = "1.1.0"
INDEX = SKILL / "references" / "sources.md"
CONTEXTS = INDEX.with_name("contexts.json")
TOPICS = dict(zip("ABCDEFG", (
    "measurement", "comparison", "statistics", "generalization",
    "bias", "claims", "verification",
)))
GUIDES = (*TOPICS.values(), "reply", "decision", "followups", "sources", "assessment", "methods", "strategy", "patterns", "formats", "journals", "chat", "figures", "figure-data")
HELPERS = ("scripts/docx_evidence.py", "scripts/percentage_counts.py", "scripts/case_lookup.py", "scripts/response_score.py",
           "scripts/audit_plan.py", "scripts/threshold_check.py",
           "scripts/figure_edits.py", "scripts/figure_check.py", "scripts/figure_data.py",
           "scripts/reply_check.py", "scripts/revision_marks.py", "scripts/review_coverage.py",
           "scripts/claim_review.py")
FILES = ("SKILL.md", "agents/openai.yaml", "references/contexts.json") + tuple(f"references/{name}.md" for name in GUIDES) + HELPERS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pages(anchor):
    return anchor["pages"].replace("-", "–")


def select_runtime(data, selection):
    """Pin both paper and issue IDs. / 同时固定论文身份与选入运行包的争议编号。"""
    papers = {p["code"]: p for p in data["papers"]}
    require(len(papers) == len(data["papers"]), "Duplicate development ID / 开发编号重复")
    require(selection.get("schema") == 1 and selection.get("papers"), "Missing selection / 缺少运行案例清单")
    spec = importlib.util.spec_from_file_location("case_lookup", SKILL / "scripts/case_lookup.py")
    lookup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lookup)
    selected, seen = [], set()
    for entry in selection["papers"]:
        code, numbers = entry["code"], entry["issues"]
        paper = papers.get(code)
        require(paper and code not in seen and paper["doi"] == entry["doi"],
                "Unknown, repeated or changed paper / 论文缺失、重复或身份变化 " + code)
        seen.add(code)
        require(isinstance(numbers, list) and numbers and all(type(n) is int and n > 0 for n in numbers)
                and numbers == sorted(set(numbers)), "Invalid issue selection / 争议选择无效 " + code)
        available = {q["id"]: q for q in paper["issues"]}
        ids = [f"{code}.{n}" for n in numbers]
        require(len(available) == len(paper["issues"]) and set(ids) <= available.keys(),
                "Missing or repeated selected issue / 所选争议缺失或重复 " + code)
        labels = entry.get("disciplines", [])
        require(isinstance(labels, list) and labels == lookup.disciplines(labels) and
                (not labels or entry.get("discipline_basis") == "provisional"),
                "Check provisional disciplines / 请核对试标学科 " + code)
        selected.append(dict(paper, issues=[available[key] for key in ids], disciplines=labels,
                             basis="provisional" if labels else "unlabelled"))
    require(len({p["doi"] for p in selected}) == len(selected), "Duplicate selected DOI / 所选 DOI 重复")
    return dict(data, papers=selected)


def contexts(data):
    """Export only curated fields. Never use a local inbox or an assessment as a source."""
    rows = []
    for p in data["papers"]:
        row = {k: p[k] for k in ("doi", "code", "title", "journal", "article_type", "study", "study_en",
                                  "disciplines", "basis")}
        row["issues"] = []
        for q in p["issues"]:
            item = {k: q[k] for k in ("id", "topic", "title", "title_en", "first_check", "first_check_en",
                                       "possible_concern", "possible_concern_en", "strategies", "strategies_en",
                                       "remaining", "remaining_en", "feedback_type")}
            for key, label in (("comment", "request"), ("response", "first_reply"), ("feedback", "follow_up")):
                event = q.get(key)
                if event:
                    item[label + "_pages"] = event["pages"]
                    for lang in ("", "_en"):
                        item[label + lang] = event["text" + lang]
            row["issues"].append(item)
        rows.append(row)
    return json.dumps(rows, ensure_ascii=False, indent=2) + "\n"


def sources(data):
    count = len(data["papers"])
    sizes = [len(p["issues"]) for p in data["papers"]]
    en = "four issues each" if set(sizes) == {4} else f"{sum(sizes)} selected issues"
    zh = "每篇选 4 个争议" if set(sizes) == {4} else f"共选 {sum(sizes)} 个争议"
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
        f"The {count} papers contribute {en}, mostly in natural sciences and medicine. They cannot establish "
        "an effect on acceptance rates. The earlier measurement example 001 is separate.", "",
        f"{count} 篇论文，{zh}。题材集中于自然科学和医学。案例不能证明某种回复提高接收率。"
        f"测量专题另列的早期案例 001 不计入这 {count} 篇。",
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


def verify(data, expected, *, paths_and_sizes=False):
    spec = importlib.util.spec_from_file_location("case_lookup", SKILL / "scripts/case_lookup.py")
    lookup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lookup)
    rules = lookup.read_guidance(INDEX.with_name("patterns.md"))
    lookup.read_formats(INDEX.with_name("formats.md"), rules)
    lookup.read_journals(INDEX.with_name("journals.md"), rules)
    require(set(lookup.CUES) == {r["rule"] for r in rules},
            "Cue list does not cover the guidance / 提示词与指引编号不对应")
    require({r["topic"] for r in rules} == set(TOPICS) and
            [r["rule"] for r in rules] == [f"R{n:02d}" for n in range(1, len(rules) + 1)],
            "Decision rule sequence or topic missing / 规则序号或主题缺失")
    for path, rendered in ((CONTEXTS, contexts(data)), (INDEX, expected)):
        encoded = rendered.encode("utf-8")
        matches = path.stat().st_size == len(encoded) if paths_and_sizes else path.read_bytes() == encoded
        require(matches, f"Outdated {path.name}. Run with --write-index / 请使用 --write-index 更新索引")
    for file in ("SKILL.md", "agents/openai.yaml"):
        require("Academic Response v" + VERSION + " " in (SKILL / file).read_text(encoding="utf-8"),
                "Inconsistent release version / 版本标记不一致 " + file)
    score_script = SKILL / "scripts/response_score.py"
    require(f'RELEASE = "{VERSION}"' in score_script.read_text(encoding="utf-8").splitlines(),
            "Outdated version on the score chart / 评分图的版本号未同步")
    for row in rules:
        for lang in ("en", "zh"):
            hits = lookup.suggest(rules, row["cue_" + lang])
            require(hits and hits[0]["rule"] == row["rule"] and hits[0]["match_type"] == "example",
                    "Ambiguous or missing example / 示例缺失或不唯一 " + row["rule"] + " " + lang)
    issues = {q["id"]: q for p in data["papers"] for q in p["issues"]}
    require(issues and len(issues) == sum(len(p["issues"]) for p in data["papers"]),
            "Empty or duplicate selection / 所选争议为空或重复")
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
    require(len(paths) == len(FILES), "Duplicate runtime path / 运行路径重复")
    linked = set()
    helper_links = set()
    for path in paths:
        require(path.is_file() and path.resolve() == path, path)
        text = path.read_text(encoding="utf-8")
        require(not any(s in text for s in ("/Users/", "/home/", "materials/", "/private/tmp/", "../knowledge/",
                                            "corpus-local/", "by_doi/", "file://")),
                "Local material in runtime source / 运行源码中有本地材料 " + path.name)
        require(not re.search(r"(?<![a-zA-Z0-9])S[0-9]{4}\.[0-9]{2}(?![0-9])", text),
                "Private case identifier / 内部案例编号 " + path.name)
        if path.suffix != ".md":
            continue
        cited = set(re.findall(r"D\d+\.\d+(?!\d)", text))
        require(cited <= set(issues), "Unknown runtime case / 未知运行案例 " + path.name)
        require(set(re.findall(r"\bR[0-9]{2}\b", text)) <= {r["rule"] for r in rules},
                "Unknown decision rule / 未知回应规则 " + path.name)
        if path.name in ("patterns.md", "formats.md", "journals.md"):
            require(not re.search(r"10\.\d{4,9}[/_]|PMC\d{4,}|https?://|\bD\d+\.\d+", text, re.I),
                    "Identifying detail in guidance / 通用规则包含文献标识")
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


def public_text(name, data):
    """Regenerate both data projections from the approved selection even on a same-size local edit."""
    if name == "references/contexts.json":
        return contexts(data)
    if name == "references/sources.md":
        return sources(data)
    return (SKILL / name).read_text(encoding="utf-8")


def verified_members(archive, *, paths_and_sizes=False):
    """Read only the exact public members after checking their paths, types and sizes."""
    expected = {"academic-response/" + name: SKILL / name for name in FILES}
    with ZipFile(archive) as z:
        require(sorted(z.namelist()) == sorted(expected), "Unexpected package paths / 包内文件清单不符")
        result = {}
        for item in z.infolist():
            path = expected[item.filename]
            require(not stat.S_ISLNK(item.external_attr >> 16) and item.file_size == path.stat().st_size,
                    "Unexpected package entry / 包内文件类型或大小不符 " + item.filename)
            if paths_and_sizes:
                continue
            body = z.read(item)
            require(body == path.read_bytes(), "Package content mismatch / 包内文件内容不符 " + item.filename)
            result[item.filename] = body
    return result


def unpack_verified(archive, destination):
    """Materialize only verified bytes in a fresh directory. / 只在新目录写出已逐项核对的内容。"""
    members = verified_members(archive)
    destination.mkdir(parents=True, exist_ok=False)
    for name, body in members.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(body)
    return destination / "academic-response"


def verify_install(folder):
    require(folder.is_dir() and not folder.is_symlink(), "Missing installation or symbolic link / 安装目录不存在或为链接")
    paths = list(folder.rglob("*"))
    require(not any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in paths), "Unexpected installation entry / 安装目录有异常文件")
    require({p.relative_to(folder).as_posix() for p in paths if p.is_file()} == set(FILES),
            "Unexpected installation paths / 安装目录文件清单不符")
    for name in FILES:
        require((folder / name).read_bytes() == (SKILL / name).read_bytes(),
                "Installation content mismatch / 安装文件内容不符 " + name)


def pack(target, data, *, paths_and_sizes=False):
    require(target.suffix == ".zip", "Use a ZIP destination / 请指定 ZIP 文件")
    require(not target.exists() and not target.is_symlink(),
            "Choose a new path for each build / 每次构建请另选新路径")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as z:
        for name in FILES:
            info = ZipInfo("academic-response/" + name)
            info.external_attr = 0o100644 << 16
            z.writestr(info, public_text(name, data).encode("utf-8"), compress_type=ZIP_DEFLATED)
    verified_members(buffer, paths_and_sizes=paths_and_sizes)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(buffer.getvalue())
    print(target, len(FILES), "files / 文件")
    verified_members(target, paths_and_sizes=paths_and_sizes)
    if paths_and_sizes:
        print("Checked package paths and sizes only. No byte-for-byte verification.")
    else:
        print("Package matches source byte for byte. / 包内文件与源码逐字节一致。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-index", action="store_true", help="Regenerate source and lookup indexes / 重新生成来源与筛选索引")
    parser.add_argument("--zip", type=Path, help="Create a local ZIP of runtime files only / 仅打包技能运行文件")
    parser.add_argument("--verify-zip", type=Path, help="Compare an existing ZIP with source / 对照源码检查已有 ZIP")
    parser.add_argument("--verify-install", type=Path, help="Compare an installed skill folder with source / 对照源码检查安装目录")
    parser.add_argument("--paths-and-sizes", action="store_true",
                        help="Compare paths and sizes only when building a ZIP")
    args = parser.parse_args()
    if args.paths_and_sizes and (not args.zip or args.verify_zip or args.verify_install or args.write_index):
        parser.error("--paths-and-sizes is for --zip only")
    data = json.loads((ROOT / "knowledge" / "cases.json").read_text(encoding="utf-8"))
    data = select_runtime(data, json.loads((ROOT / "knowledge" / "runtime_cases.json").read_text(encoding="utf-8")))
    current = sources(data)
    if args.write_index:
        INDEX.write_bytes(current.encode("utf-8"))
        CONTEXTS.write_bytes(contexts(data).encode("utf-8"))
    verify(data, current, paths_and_sizes=args.paths_and_sizes)
    print("References and development IDs verified / 参考链接与开发编号已核对")
    if args.zip:
        pack(args.zip, data, paths_and_sizes=args.paths_and_sizes)
    if args.verify_zip:
        verified_members(args.verify_zip)
        print("Verified ZIP contents / 已逐字节核对 ZIP 内容", len(FILES))
    if args.verify_install:
        verify_install(args.verify_install)
        print("Verified installation / 已逐字节核对安装文件", len(FILES))


if __name__ == "__main__":
    main()
