"""Validate the development corpus and build portable or local Markdown views."""
import argparse
import hashlib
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
DEV = [f"D{n:02d}" for n in range(1, 17)]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signature(text):
    # PDF text can contain line breaks, soft hyphens and broken ligatures.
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
    require([p["code"] for p in PAPERS] == DEV, "Expected exactly D01 to D16")
    require(len({p["doi"] for p in PAPERS}) == len(DEV), "Repeated DOI")
    counts = Counter()
    for paper in PAPERS:
        code = paper["code"]
        documents = {}
        for kind in ("publication", "peer_review"):
            source = paper["sources"][kind]
            rel = f"development/{code}/{kind}.pdf"
            require(source["file"] == rel, f"Unexpected file {code}")
            link = urlsplit(source["url"])
            require(link.scheme == "https" and link.hostname and link.username is None and
                    not link.query and not link.fragment, f"Expected a public document URL for {code}")
            if pdf:
                path = MATERIALS / rel
                require(hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], rel)
                documents[kind] = text_pages(path)
                require(len(documents[kind]) == source["pages"], rel)
                counts["pdf"] += 1
        require(len(paper["issues"]) == 4, code)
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


def locator(url, ref):
    num = ref["pages"].split("-")[0]
    return f"[第 {ref['pages'].replace('-', '–')} 页]({url}#page={num}) " + chr(96) + ref["phrase"] + chr(96)


def card(paper, local=False):
    code = paper["code"]
    review, pub = (paper["sources"][k] for k in ("peer_review", "publication"))
    review_url, pub_url = review["url"], pub["url"]
    if local:
        for source in (review, pub):
            require((MATERIALS / source["file"]).is_file(), source["file"])
        review_url = "../../materials/" + review["file"]
        pub_url = "../../materials/" + pub["file"]
        sources = (f"[本地审稿往来]({review_url})（{review['pages']} 页） · "
                   f"[公开审稿原件]({review['url']}) · [本地发表版]({pub_url})（{pub['pages']} 页）")
    else:
        sources = (f"[公开审稿原件]({review_url})（{review['pages']} 页） · "
                   f"[发表版]({pub_url})（{pub['pages']} 页）")
    items = [f"# {code} · {paper['study']}",
             f"[{paper['title']}](https://doi.org/{paper['doi']})",
             f"{paper['journal']} · {paper['article_type']} · 在线发表 {paper['date']} · DOI {paper['doi']}",
             f"{sources} · [知识库](../README.md) · [争议索引](../index.md)",
             "**轮次与页码**　" + paper["history"],
             "> R 代表审稿人。页码从 PDF 第一页起算。英文短语用于查找原文。待核对的判断及可能意图是维护者的归纳，不能当作原文引语。"
             "作者行动依据回复信，发表版仅核对标出的位置。未列后续记录时，处理结果未知。"]
    for i, q in enumerate(paper["issues"], 1):
        status, fb, pubref = q["feedback_type"], q["feedback"], q["publication"]
        items.extend([f'<a id="issue-{i}"></a>\n\n## {q["id"]} · {q["title"]}',
                      " · ".join(filter(None, (TOPICS[q["topic"]], q["round"], q["speaker"], q["point"]))),
                      f"**明确意见**　{q['comment']['text']} {locator(review_url, q['comment'])}",
                      f"**待核对的判断**　{q['claim']}。",
                      f"**可能的审稿意图与证据缺口**　{q['possible_concern']}",
                      f"**先查什么**　{q['first_check']}",
                      f"**当次答复**　{q['response']['text']} {locator(review_url, q['response'])}"])
        if fb:
            items.append(f"**后续 · {FEEDBACK[status]}**　{fb['text']} {locator(review_url, fb)}")
            for key, label in (("reply", "后续答复"), ("last", "再后反馈")):
                if key in fb:
                    v = fb[key]
                    items.append(f"**{label}**　{v['text']} {locator(review_url, v)}")
        else:
            items.append("**后续未知**　本条未配到可判读的后续评价。")
        if pubref:
            tag = "发表版 · 部分可查" if pubref.get("partial") else "发表版定位"
            links = [locator(pub_url, pubref)]
            if "also" in pubref:
                links.append(locator(pub_url, pubref["also"]))
            items.append(f"**{tag}**　{pubref['text']} " + " · ".join(links))
        items.append("**策略与剩余疑问**　" + "、".join(q["strategies"]) + "。"
                     + q["remaining"])
    return "\n\n".join(items) + "\n"


def link(q):
    code, no = q["id"].split(".")
    return f"[{q['id']}](cases/{code}.md#issue-{no})"


def index():
    all_items = [q for p in PAPERS for q in p["issues"]]
    lines = ["# 争议索引", "", "[回到知识库](README.md) · [多轮追问对照](followups.md)", "",
             "按受影响的主要判断分组。点击编号查看原始定位、当次答复、后续记录与适用边界。"
             "一项争议只计一个主题，同一论文可出现在多个主题下。"]
    for abbr, topic in TOPICS.items():
        group = [q for q in all_items if q["topic"] == abbr]
        count = len({q["id"].split(".")[0] for q in group})
        lines += ["", f"## {abbr} · {topic}", "", f"{count} 篇论文，{len(group)} 条争议。",
                  "", "| 编号 | 争议 | 先核对的材料 | 后续证据 |", "|---|---|---|---|"]
        for q in group:
            lines.append(f"| {link(q)} | {q['title']} | {q['first_check']} | {FEEDBACK[q['feedback_type']]} |")
    lines += ["", "## 按论文查找", "", "| 论文 | 期刊 | 类型 | 选取的争议 |", "|---|---|---|---|"]
    for p in PAPERS:
        lines.append(f"| [{p['code']} · {p['study']}](cases/{p['code']}.md) | {p['journal']} | "
                     + p["article_type"] + " | " + "、".join(q['title'] for q in p['issues']) + " |")
    return "\n".join(lines) + "\n"


def followups():
    lines = ["# 同一争议如何进入下一轮", "", "[回到知识库](README.md) · [全部争议](index.md)", "",
             "这里仅收录同一审稿人继续追问同一争议的记录。每条从所选意见开始，当次答复可能已是复审。"
             "点击编号可查原页和发表版。后续评价仅限当前记录，未配到时保留未知。"]
    for p in PAPERS:
        for q in p["issues"]:
            if q["feedback_type"] != "followup":
                continue
            f = q["feedback"]
            lines += ["", f"## {link(q)} · {q['title']}", "",
                      "**当时问了什么**　" + q["comment"]["text"], "",
                      "**当次答复**　" + q["response"]["text"], "",
                      "**继续追问**　" + f["text"], "",
                      "**接下来怎么处理**　" + f["reply"]["text"] +
                      f.get("last", {}).get("text", "本条未配到对这次答复的进一步评价。"), "",
                      "**仍需留意**　" + q["remaining"]]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Check hashes and page phrases using pypdfium2")
    parser.add_argument("--check", action="store_true", help="Check the generated Markdown without writing")
    parser.add_argument("--local-links", action="store_true",
                        help="Also build offline/ cards pointing to local development PDFs")
    args = parser.parse_args()
    counts = validate(args.pdf)
    views = {f"cases/{p['code']}.md": card(p) for p in PAPERS}
    if args.local_links:
        views.update({f"offline/{p['code']}.md": card(p, local=True) for p in PAPERS})
    views.update({"index.md": index(), "followups.md": followups()})
    for path, content in views.items():
        target = HOME / path
        if args.check:
            require(target.read_text(encoding="utf-8") == content, path + " is out of date")
        else:
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(content, encoding="utf-8")
    print(len(views), "views", dict(counts))


if __name__ == "__main__":
    main()
