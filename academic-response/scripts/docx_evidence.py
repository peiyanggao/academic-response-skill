"""Locate body text and direct revision marks in a DOCX. / 在 DOCX 正文中定位文字与直接修订标记。"""
import argparse
from itertools import groupby
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

MAX_XML = 16 * 1024 * 1024
NAMESPACES = ("http://schemas.openxmlformats.org/wordprocessingml/2006/main",
              "http://purl.oclc.org/ooxml/wordprocessingml/main")
MARKS = {"ins": "added", "moveTo": "moved_in", "del": "deleted", "moveFrom": "moved_out"}
BREAKS = {"br": "\n", "cr": "\n", "tab": "\t", "ptab": "\t", "noBreakHyphen": "\u2011"}
OPAQUE = {"drawing", "pict", "object", "txbxContent", "sym", "altChunk",
          "footnoteReference", "endnoteReference", "footnoteRef", "endnoteRef",
          "separator", "continuationSeparator", "pgNum", "fldChar", "instrText", "delInstrText"}
GAP = "\ufffc"  # Object replacement character. / 未解析内容的占位符。
REMOVED = {"deleted", "moved_out"}
INSERTED = {"added", "moved_in"}


def find_terms(spans, terms):
    """Search each reading separately. / 分开检索修订前后的文字。"""
    views = {}

    def add(name, text):
        views.setdefault(name, []).append(text.casefold())

    def project(skip, plain, struck):
        visible = (part for part in spans if skip.isdisjoint(part["marks"]))
        for strike, parts in groupby(visible, key=lambda p: "strike" in p["marks"]):
            add(struck if strike else plain, "".join(p["text"] for p in parts))

    # Never join deleted and inserted text into an artificial match.
    # 不拼接互相替换的文字，手工删除线单独标明。
    project(REMOVED | {"hidden"}, "current", "strike")
    if any((REMOVED | INSERTED).intersection(p["marks"]) for p in spans):
        project(INSERTED | {"hidden"}, "before_changes", "before_strike")
    for part in spans:
        if "hidden" in part["marks"]:
            add("hidden", part["text"])

    hits = {}
    for term, folded in terms.items():
        labels = [name for name, chunks in views.items() if any(folded in s for s in chunks)]
        if labels:
            hits[term] = labels
    return hits


def body_xml(path):
    # Read a single part in memory. No extraction, links or macros. / 仅读取正文，内存处理，不解包、不访问链接、不运行宏。
    with ZipFile(path) as archive:
        name = "word/document.xml"
        if archive.namelist().count(name) != 1 or archive.getinfo(name).file_size > MAX_XML:
            raise ValueError("Missing, duplicate or oversized body. / 正文缺失、重复或超出大小限制。")
        with archive.open(name) as part:
            data = part.read(MAX_XML + 1)
    if len(data) > MAX_XML or b"<!DOCTYPE" in data.replace(b"\x00", b"").upper():
        raise ValueError("Unsupported XML declarations or size. / 不支持此 XML 声明或大小。")
    root = ET.fromstring(data)
    for uri in NAMESPACES:
        w = "{" + uri + "}"
        if root.tag == w + "document" and root.find(w + "body") is not None:
            return w, root.find(w + "body")
    raise ValueError("Unsupported Word document. / 无法识别 Word 正文。")


def inspect(path, terms=()):
    w, body = body_xml(path)
    terms = {s: s.casefold() for s in terms}
    if any(not s.strip() for s in terms):
        raise ValueError("Enter a nonempty search term. / 请输入非空检索词。")
    items, warnings = [], set()
    counters = {"p": 0, "tbl": 0}

    def tag(node):
        return node.tag[len(w):] if node.tag.startswith(w) else ""

    def opaque(node):
        # Do not concatenate alternatives, or collect the runs inside a formula or text box.
        # 不拼接兼容分支，也不抽取公式与文本框中的文字。
        return tag(node) in OPAQUE or node.tag.endswith(("}AlternateContent", "}oMath", "}oMathPara"))

    def flags(node, marks):
        kind = tag(node)
        if kind in MARKS:
            marks = marks | {MARKS[kind]}
        if kind == "r":
            props = node.find(w + "rPr")
            if props is not None:
                for prop in props:
                    name = tag(prop)
                    if prop.get(w + "val", "1").lower() in ("0", "off", "false"):
                        continue
                    if name in ("strike", "dstrike"):
                        marks = marks | {"strike"}
                    if name in ("vanish", "webHidden"):
                        marks = marks | {"hidden"}
        return marks

    def paragraph(node, cell, marks):
        counters["p"] += 1
        spans = []

        def gap(active):
            warnings.add("embedded_content_skipped")
            # Preserve the revision scope. Removing manual strike text must not erase a gap.
            # 保留修订范围。忽略手工删除线时仍要断开。
            boundary = sorted((active - {"strike"}) | {"unread"})
            if not spans or spans[-1]["marks"] != boundary:
                spans.append({"text": GAP, "marks": boundary})

        def visit(el, active):
            k = tag(el)
            if k in ("pPr", "rPr", "tblPr", "trPr", "tcPr"):
                return
            if opaque(el) or (k == "p" and el is not node):
                gap(active)
                return
            current = flags(el, active)
            if k == "fldSimple":
                # A cached result can be located on its own. Never run the field or join across it.
                gap(current)
                for child in el:
                    visit(child, current)
                gap(current)
                return
            if k in BREAKS:
                current = current - {"strike"}
            if k == "delText":
                current = current | {"deleted"}
            text = (el.text or "") if k in ("t", "delText") else BREAKS.get(k)
            if text:
                if spans and spans[-1]["marks"] == sorted(current):
                    spans[-1]["text"] += text
                else:
                    spans.append({"text": text, "marks": sorted(current)})
            for child in el:
                visit(child, current)

        visit(node, marks)

        def join(skip):
            return "".join(s["text"] for s in spans if skip.isdisjoint(s["marks"])).strip(GAP)

        projected = join(REMOVED | {"hidden"})
        unstruck = join(REMOVED | {"hidden", "strike"})
        entry = {"paragraph": counters["p"], "text": projected}
        if terms:
            hits = find_terms(spans, terms)
            if projected != unstruck:
                cleaned = unstruck.casefold()
                for term, folded in terms.items():
                    if folded in cleaned and "current" not in hits.get(term, ()):
                        hits.setdefault(term, []).append("without_strikes")
            if not hits:
                return
            entry["matched_in"] = hits
        if cell:
            entry["table_row_cell"] = list(cell)
        if projected != unstruck:
            entry["without_strikes"] = unstruck
        if any(s["marks"] for s in spans):
            entry["spans"] = spans
        items.append(entry)

    def walk(node, cell=(), marks=frozenset()):
        k = tag(node)
        if opaque(node):
            warnings.add("embedded_content_skipped")
            return
        if k == "p":
            paragraph(node, cell, marks)
            return
        if k == "tbl":
            counters["tbl"] += 1
            cell = [counters["tbl"], 0, 0]
        # Count physical rows and cells, including wrapped content controls.
        # 按 XML 中实际行、单元格顺序计数，兼顾内容控件中的表格。
        if k == "tr" and cell:
            cell[1] += 1
            cell[2] = 0
            if node.find(w + "trPr/" + w + "del") is not None:
                marks = marks | {"deleted"}
            if node.find(w + "trPr/" + w + "ins") is not None:
                marks = marks | {"added"}
        elif k == "tc" and cell:
            cell[2] += 1
            if node.find(w + "tcPr/" + w + "cellDel") is not None:
                marks = marks | {"deleted"}
            if node.find(w + "tcPr/" + w + "cellIns") is not None:
                marks = marks | {"added"}
        marks = flags(node, marks)
        for child in node:
            walk(child, cell, marks)

    for el in body.iter():
        if opaque(el) or tag(el) in ("fldSimple", "pPrChange", "rPrChange", "cellDel", "cellIns",
                                    "vMerge", "gridSpan", "tblPrChange", "trPrChange", "tcPrChange"):
            warnings.add("check_layout_fields_and_revisions")
    walk(body)
    return {
        "scope": "Body only, direct marks, physical table cells. Verify styles, fields, layout and omissions in Word. / 仅正文、直接标记及物理单元格。样式、域、版面和缺漏须查 Word。",
        "paragraphs_scanned": counters["p"], "warnings": sorted(warnings), "matches": items,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Local DOCX / 本地 DOCX")
    parser.add_argument("--find", action="append", default=[], help="Literal phrase, repeat for alternatives / 按字面检索，可多次指定")
    args = parser.parse_args()
    try:
        result = inspect(args.file, args.find)
    except (BadZipFile, OSError, RuntimeError, ET.ParseError, ValueError, LookupError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
