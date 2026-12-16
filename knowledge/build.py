"""Validate the development corpus and build portable or local Markdown views. / 检查开发资料，生成在线或本地 Markdown 页面。"""
import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

HOME = Path(__file__).resolve().parent
MATERIALS = HOME.parent / "materials"
DATA = json.loads((HOME / "cases.json").read_text(encoding="utf-8"))
TOPICS = DATA["topics"]
FEEDBACK = DATA["feedback_types"]
PAPERS = DATA["papers"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signature(text):
    # PDF text can contain line breaks, soft hyphens and broken ligatures. / PDF 中可能有换行、软连字符和拆开的连字。
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKC", text).lower())


def text_pages(path):
    import pypdfium2 as pdf
    with pdf.PdfDocument(path) as doc:
        output = []
        for num in range(len(doc)):
            page = doc[num]
            text = page.get_textpage()
            output.append(signature(text.get_text_bounded()))
            text.close()
            page.close()
    return output


def anchors(q):
    yield "peer_review", q["comment"]
    yield "peer_review", q["response"]
    if q["feedback"]:
        yield "peer_review", q["feedback"]
        for key in ("reply", "last"):
            if key in q["feedback"]:
                yield "peer_review", q["feedback"][key]
    if q["publication"]:
        yield "publication", q["publication"]
        if "also" in q["publication"]:
            yield "publication", q["publication"]["also"]


def validate(pdf):
    expected_sizes = {}
    if pdf:
        manifest = json.loads((MATERIALS / "manifest.json").read_text(encoding="utf-8"))
        for entry in manifest:
            if entry["group"] == "development":
                for kind in ("publication", "peer_review"):
                    source = entry[kind]
                    expected_sizes[(entry["doi"], source["file"])] = int(source["bytes"])
        print("PDFs checked by path, size, page count and selected text. / PDF 核对路径、大小、页数及定位文字。")
    require(PAPERS and [p["code"] for p in PAPERS] == [f"D{n:02d}" for n in range(1, len(PAPERS) + 1)],
            "Append development papers in order / 请按顺序追加开发论文")
    require(len({p["doi"].strip().lower() for p in PAPERS}) == len(PAPERS), "Repeated DOI / DOI 重复")
    counts = Counter()
    for paper in PAPERS:
        code = paper["code"]
        documents = {}
        for kind in ("publication", "peer_review"):
            source = paper["sources"][kind]
            rel = f"development/{code}/{kind}.pdf"
            require(source["file"] == rel, f"Unexpected file / 非预期文件 {code}")
            link = urlsplit(source["url"])
            require(link.scheme == "https" and link.hostname and link.username is None and
                    not link.query and not link.fragment, f"Expected a public document URL / 需要公开文件链接 {code}")
            if pdf:
                path = MATERIALS / rel
                require(path.resolve() == path and path.is_file() and
                        path.stat().st_size == expected_sizes.get((paper["doi"], rel)), rel)
                documents[kind] = text_pages(path)
                require(len(documents[kind]) == source["pages"], rel)
                counts["pdf"] += 1
        require(isinstance(paper["issues"], list) and paper["issues"], code)
        for pos, q in enumerate(paper["issues"], 1):
            name = q["id"]
            require(name == f"{code}.{pos}" and q["topic"] in TOPICS, name)
            for field in ("title", "claim", "first_check", "possible_concern",
                          "remaining", "speaker", "round", "strategies"):
                require(q[field], (name, field))
            fb, state = q["feedback"], q["feedback_type"]
            require(state in FEEDBACK and (fb is None) == (state == "unknown"), name)
            if fb:
                require((state == "cross_reviewer") == (fb["speaker"] != q["speaker"]), name)
                if state == "followup":
                    require("reply" in fb, name)
            for kind, ref in anchors(q):
                pages = list(map(int, ref["pages"].split("-")))
                first, last = pages[0], pages[-1]
                require(1 <= first <= last <= paper["sources"][kind]["pages"], name)
                phrase = signature(ref["phrase"])
                require(phrase, name)
                if pdf:
                    require(any(phrase in s for s in documents[kind][first-1:last]),
                            (name, kind, ref["pages"], ref["phrase"]))
                counts[kind] += 1
            counts[state] += 1
    return counts


def check_pair(record, key, name):
    """Check both languages for one field. / 检查同一字段的两种语言。"""
    en, zh = record.get(key + "_en"), record.get(key)
    require(isinstance(en, str) and re.search(r"[a-zA-Z]{2}", en) and not re.search(r"[一-鿿]", en) and
            isinstance(zh, str) and re.search(r"[一-鿿]", zh),
            f"Missing translation / 缺少译文: {name} {key}")
    numbers = r"[0-9]+(?:\.[0-9]+)?"
    require(sorted(re.findall(numbers, en.replace(",", ""))) == sorted(re.findall(numbers, zh.replace(",", ""))),
            f"Check numbers in translation / 核对两种语言的数字: {name} {key}")


def check_translations():
    require(DATA.get("schema") == 2, "Expected bilingual schema 2 / 需要第 2 版双语数据格式")
    for key in ("topics", "feedback_types"):
        require(DATA[key].keys() == DATA[key + "_en"].keys(), key)
        for code, label in DATA[key].items():
            check_pair({"label": label, "label_en": DATA[key + "_en"][code]}, "label", code)
    for p in PAPERS:
        for key in ("study", "history"):
            check_pair(p, key, p["code"])
        for q in p["issues"]:
            for key in ("title", "claim", "possible_concern", "first_check", "remaining",
                        "round", "speaker", "point"):
                if key not in ("speaker", "point") or re.search(r"[一-鿿]", q[key]):
                    check_pair(q, key, q["id"])
            require(len(q["strategies"]) == len(q["strategies_en"]), q["id"])
            for zh, en in zip(q["strategies"], q["strategies_en"]):
                check_pair({"strategy": zh, "strategy_en": en}, "strategy", q["id"])
            for kind, ref in anchors(q):
                if "text" in ref or "text_en" in ref:
                    check_pair(ref, "text", (q["id"], kind, ref["pages"]))


def value(record, key, en):
    return record[key + "_en"] if en and key + "_en" in record else record[key]


def locator(url, ref, en):
    num = ref["pages"].split("-")[0]
    pages = ref["pages"].replace("-", "–")
    prefix = "pp. " if "–" in pages else "p. "
    label = prefix + pages if en else f"第 {pages} 页"
    return f"[{label}]({url}#page={num}) `{ref['phrase']}`"


def bilingual(title, render):
    return (f"# {title}\n\n[English](#english) · [中文](#中文)\n\n"
            f"## English\n\n{render(True)}\n\n## 中文\n\n{render(False)}\n")


def card(paper, local=False):
    code = paper["code"]
    review, pub = (paper["sources"][k] for k in ("peer_review", "publication"))

    def url(source):
        if local:
            require((MATERIALS / source["file"]).is_file(), source["file"])
            return "../../materials/" + source["file"]
        return source["url"]

    def render(en):
        lang = "english" if en else "中文"

        def t(english, chinese):
            return english if en else chinese

        def cited(label, source, record):
            return f"**{label}**　{value(record, 'text', en)} {locator(url(source), record, en)}"

        review_link = f"[{t('Peer review', '审稿往来')}]({url(review)})"
        if local:
            review_link += f" · [{t('Public original', '公开原件')}]({review['url']})"
        pub_link = f"[{t('Published paper', '发表版')}]({url(pub)})"
        items = [
            f"[{paper['title']}](https://doi.org/{paper['doi']})",
            f"{paper['journal']} · {paper['article_type']} · {t('Online', '在线发表')} {paper['date']} · DOI {paper['doi']}",
            f"{review_link} ({review['pages']} {t('pages', '页')}) · {pub_link} ({pub['pages']} {t('pages', '页')}) · "
            f"[{t('Library', '知识库')}](../README.md#{lang}) · [{t('Issue index', '争议索引')}](../index.md#{lang})",
            f"**{t('Rounds and pages', '轮次与页码')}**　{value(paper, 'history', en)}",
            t("> R denotes a reviewer. Count pages from the first page of each PDF. Search for the exact English fragments. "
              "Claims and possible concerns are the maintainers’ interpretations. Actions come from the replies. "
              "Only the cited passages of the published paper were checked. Missing follow-up leaves the outcome unknown.",
              "> R 代表审稿人。页码从 PDF 第一页起算。英文短语用于查找原文。待核对的判断及可能意图是维护者的归纳，不能当作原文引语。"
              "作者行动依据回复信，发表版仅核对标出的位置。未列后续记录时，处理结果未知。")
        ]
        for i, q in enumerate(paper["issues"], 1):
            status, fb, pubref = q["feedback_type"], q["feedback"], q["publication"]
            anchor = f"issue-{i}"
            other = anchor if en else anchor + "-en"
            if en:
                anchor += "-en"
            labels = [value(DATA, "topics", en)[q["topic"]]]
            labels.extend(value(q, k, en) for k in ("round", "speaker", "point"))
            items.extend([
                f'<a id="{anchor}"></a>\n\n### {q["id"]} · {value(q, "title", en)}',
                " · ".join(filter(None, labels)) + f" · [{t('中文', 'English')}](#{other})",
                cited(t("Explicit comment", "明确意见"), review, q["comment"]),
                f"**{t('Claim to check', '待核对的判断')}**　{value(q, 'claim', en)}{t('.', '。')}",
                f"**{t('Possible concern and evidence gap', '可能的审稿意图与证据缺口')}**　{value(q, 'possible_concern', en)}",
                f"**{t('Check first', '先查什么')}**　{value(q, 'first_check', en)}",
                cited(t("Reply", "当次答复"), review, q["response"])
            ])
            if fb:
                feedback = value(DATA, "feedback_types", en)[status]
                items.append(cited(t("Feedback", "后续") + " · " + feedback, review, fb))
                for key, label in (("reply", t("Next reply", "后续答复")), ("last", t("Later feedback", "再后反馈"))):
                    if key in fb:
                        items.append(cited(label, review, fb[key]))
            else:
                items.append(t("**Outcome unknown**　No interpretable follow-up could be matched to this item.",
                               "**后续未知**　本条未配到可判读的后续评价。"))
            if pubref:
                tag = t("Published paper", "发表版定位")
                if pubref.get("partial"):
                    tag = t("Published paper · partially verified", "发表版 · 部分可查")
                entry = cited(tag, pub, pubref)
                if "also" in pubref:
                    entry += " · " + locator(url(pub), pubref["also"], en)
                items.append(entry)
            strategies = t(" · ", "、").join(value(q, "strategies", en))
            items.append(f"**{t('Strategies and remaining questions', '策略与剩余疑问')}**　"
                         + strategies + t(". ", "。") + value(q, "remaining", en))
        return "\n\n".join(items)

    return bilingual(f"{code} · {paper['study_en']} / {paper['study']}", render)


def link(q, en):
    code, no = q["id"].split(".")
    suffix = "-en" if en else ""
    return f"[{q['id']}](cases/{code}.md#issue-{no}{suffix})"


def index_section(en):
    all_items = [q for p in PAPERS for q in p["issues"]]
    lang = "english" if en else "中文"
    lines = [
        "[Library](README.md#english) · [Follow-ups](followups.md#english)" if en else
        "[回到知识库](README.md#中文) · [多轮追问对照](followups.md#中文)", "",
        "Issues are grouped by the main claim at stake. Open an ID for sources, replies, later feedback and limits. "
        "Each issue has one primary topic. Papers can appear under several topics." if en else
        "按受影响的主要判断分组。点击编号查看原始定位、当次答复、后续记录与适用边界。"
        "一项争议只计一个主题，同一论文可出现在多个主题下。"]
    for abbr, topic in value(DATA, "topics", en).items():
        group = [q for q in all_items if q["topic"] == abbr]
        count = len({q["id"].split(".")[0] for q in group})
        lines += ["", f"### {abbr} · {topic}", "",
                  f"{count} papers, {len(group)} issues." if en else f"{count} 篇论文，{len(group)} 条争议。", "",
                  "| ID | Issue | What to check first | Feedback |" if en else "| 编号 | 争议 | 先核对的材料 | 后续证据 |",
                  "|---|---|---|---|"]
        for q in group:
            status = value(DATA, "feedback_types", en)[q["feedback_type"]]
            lines.append(f"| {link(q, en)} | {value(q, 'title', en)} | {value(q, 'first_check', en)} | {status} |")
    lines += ["", "### By paper" if en else "### 按论文查找", "",
              "| Paper | Journal | Type | Selected issues |" if en else "| 论文 | 期刊 | 类型 | 选取的争议 |",
              "|---|---|---|---|"]
    for p in PAPERS:
        titles = (" · " if en else "、").join(value(q, "title", en) for q in p["issues"])
        lines.append(f"| [{p['code']} · {value(p, 'study', en)}](cases/{p['code']}.md#{lang}) | "
                     f"{p['journal']} | {p['article_type']} | {titles} |")
    return "\n".join(lines)


def followup_section(en):
    lines = [
        "[Library](README.md#english) · [All issues](index.md#english)" if en else
        "[回到知识库](README.md#中文) · [全部争议](index.md#中文)", "",
        "Here the same reviewer pursued the same issue. Each entry starts with the selected comment, which may "
        "itself come from re-review. Open an ID for original pages and the publication. Feedback covers only "
        "the visible record. Missing assessments remain unknown." if en else
        "这里仅收录同一审稿人继续追问同一争议的记录。每条从所选意见开始，当次答复可能已是复审。"
        "点击编号可查原页和发表版。后续评价仅限当前记录，未配到时保留未知。"]
    for p in PAPERS:
        for q in p["issues"]:
            if q["feedback_type"] != "followup":
                continue
            f = q["feedback"]
            last = ("No further assessment of this reply was matched." if en else "本条未配到对这次答复的进一步评价。")
            if "last" in f:
                last = value(f["last"], "text", en)
            lines += ["", f"### {link(q, en)} · {value(q, 'title', en)}", ""]
            fields = [
                ("Question", "当时问了什么", value(q["comment"], "text", en)),
                ("Reply", "当次答复", value(q["response"], "text", en)),
                ("Follow-up", "继续追问", value(f, "text", en)),
                ("Next steps", "接下来怎么处理", value(f["reply"], "text", en) + (" " if en else "") + last),
                ("What remains", "仍需留意", value(q, "remaining", en))]
            lines.append("\n\n".join(f"**{a if en else b}**　{body}" for a, b, body in fields))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Check paths, sizes and page phrases / 核对路径、大小与页内定位短语")
    parser.add_argument("--check", action="store_true", help="Check the generated Markdown without writing / 只检查已生成的页面")
    parser.add_argument("--paths-and-sizes", action="store_true",
                        help="Check generated paths and sizes without comparing file contents")
    parser.add_argument("--local-links", action="store_true",
                        help="Also build offline/ cards pointing to local development PDFs / 同时生成链接本地开发组 PDF 的离线页面")
    args = parser.parse_args()
    check_translations()
    counts = validate(args.pdf)
    views = {f"cases/{p['code']}.md": card(p) for p in PAPERS}
    if args.local_links:
        views.update({f"offline/{p['code']}.md": card(p, local=True) for p in PAPERS})
    views.update({"index.md": bilingual("Issue index / 争议索引", index_section),
                  "followups.md": bilingual("How issues carry into the next round / 同一争议如何进入下一轮", followup_section)})
    for path, content in views.items():
        target = HOME / path
        if args.paths_and_sizes:
            require(target.is_file() and target.stat().st_size == len(content.encode("utf-8")),
                    path + " is missing or has an unexpected size")
        elif args.check:
            require(target.is_file() and target.read_bytes() == content.encode("utf-8"), path + " is out of date / 需要重新生成")
        else:
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(content.encode("utf-8"))
    print(len(views), "views / 页面", dict(counts))


if __name__ == "__main__":
    main()
