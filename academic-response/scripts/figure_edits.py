"""Preview or apply literal figure-source edits to new copies. / 预演改图，按原句定位后另存副本。"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from xml.parsers import expat
from xml.sax.saxutils import escape


LIMIT = 8 * 1024 * 1024
PLAN_LIMIT = 512 * 1024
FORMATS = {".py", ".r", ".tex", ".txt", ".md", ".qmd", ".rmd", ".svg"}
FIELDS = {"file", "point", "panel", "old", "new"}

# A clipped callout can look unique yet silently corrupt the panel suffix or a range.
FIG_END = re.compile(
    r"(?:(?<![a-z0-9])fig(?:ure)?s?\.?|图)\s*[a-z]{0,2}\s*\d+(?:\.\d+)*"
    r"(?:\.?[a-z]|\s*\([a-z]\))?[ \t]*\Z", re.I)
PANEL = r"(?:[a-z]|[a-z]{0,2}\d+(?:\.\d+)*\.?[a-z]?)(?![a-z0-9])"
JOIN = r"(?:[‐‑‒–—−~至到,、/和或及&-]|(?:to|through|and|or)\b)"
FIG_CONTINUATION = re.compile(
    r"[a-z0-9_]|[ \t]*(?:\.(?:\d|[a-z](?![a-z]))|"
    rf"\([ \t]*{PANEL}[ \t]*(?:\)|{JOIN})|"
    rf"{JOIN}[ \t]*(?:\([ \t]*)?{PANEL})|[ \t]+[a-z](?![a-z0-9])", re.I)
FIG_QUALIFIER = re.compile(
    r"(?:\b(?:extended\s+data|supplementary|supplemental|suppl\.?|appendix|main|supplement)|"
    r"补充材料|补充|附|扩展数据|扩展|主|副|补|子|分)\s*\Z", re.I)


def check_callout(old, body, start, stop, prefix):
    # Restrict the check to recognizable callouts. Parentheses and dashes may be full-width.
    old = unicodedata.normalize("NFKC", old)
    if FIG_END.search(old):
        tail = unicodedata.normalize("NFKC", body[stop:stop + 256].decode("utf-8", "ignore"))
        # A soft line wrap can separate the panel suffix from the number.
        tail = re.sub(r"(?<!\n)\n(?!\n)", " ", tail)
        require(not FIG_CONTINUATION.match(tail), prefix +
                "partial figure reference, include the full range and context / 请包含完整图号、范围及上下文")
    if re.match(r"\s*(?:fig(?:ure)?s?\.?|图)\s*[a-z]{0,2}\s*\d", old, re.I):
        lead = body[max(0, start-256):start].decode("utf-8", "ignore")
        require(not FIG_QUALIFIER.search(unicodedata.normalize("NFKC", lead)), prefix +
                "include the figure qualifier and context / 请包含图号前的类别及上下文")


def svg_labels(raw, scopes=None):
    """Locate simple SVG labels without rendering, loading links or rewriting the XML tree."""
    invalid = "Unsupported or active SVG. Edit the original chart / SVG 结构复杂或含活动内容，请改原绘图文件"
    namespace = "http://www.w3.org/2000/svg "
    tags = {"svg", "g", "title", "desc", "path", "line", "rect", "circle", "ellipse", "polyline",
            "polygon", "text", "defs", "clipPath", "style", "use", "metadata"}
    metadata = ("http://www.w3.org/1999/02/22-rdf-syntax-ns# ", "http://purl.org/dc/elements/1.1/ ",
                "http://creativecommons.org/ns# ")
    parser = expat.ParserCreate(encoding="UTF-8", namespace_separator=" ")
    stack, labels, ids, uses = [], {}, {}, []

    def reject(*_):
        raise ValueError(invalid)

    def doctype(root, system, public, internal):
        # Matplotlib declares this DTD. Expat never loads the external subset.
        require(not internal and root == "svg" and public == "-//W3C//DTD SVG 1.1//EN" and
                system == "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd", invalid)

    def start(name, attrs):
        tag = name[len(namespace):] if name.startswith(namespace) else ""
        require(len(stack) < 100 and (stack or tag == "svg"), invalid)
        require(tag in tags or (name.startswith(metadata) and any(s[0] == "metadata" for s in stack)), invalid)
        require(not stack or stack[-1][0] not in {"text", "style"}, invalid)
        for key, value in attrs.items():
            local = key.rsplit(" ", 1)[-1].lower()
            require(not local.startswith("on") and local not in {"base", "src"}, invalid)
            if local == "id":
                require(value not in ids, invalid)
                ids[value] = tag
            if local == "href":
                require(tag == "use" and re.fullmatch(r"#[\w.:-]+", value), invalid)
                uses.append(value[1:])
            if local == "style":
                require(not re.search(r"[\\@{}()]|/\*", value), invalid)
            if local not in {"id", "d"} and re.search(r"url\s*\(|\\|/\*", value, re.I):
                require(local == "clip-path" and re.fullmatch(r"url\(#[\w.:-]+\)", value), invalid)
        stack.append([tag, None, [], attrs.get("id"), parser.CurrentByteIndex])

    def content(value):
        if stack and stack[-1][0] in ("text", "style"):
            if stack[-1][1] is None:
                stack[-1][1] = parser.CurrentByteIndex
            stack[-1][2].append(value)

    def end(_):
        tag, begin, chunks, label_id, _ = stack.pop()
        if tag == "style":
            require(re.sub(r"\s+", "", "".join(chunks)) in
                    {"*{stroke-linejoin:round;stroke-linecap:butt}", "*{stroke-linejoin:round;stroke-linecap:butt;}"}, invalid)
        if tag != "text" or not chunks:
            return
        require(all(s[0] in {"g", "svg"} for s in stack), invalid)
        # Restrict the splice to the character content, never attributes or geometry.
        label = "".join(chunks)
        key = unicodedata.normalize("NFC", " ".join(label.split()))
        labels.setdefault(key, []).append((begin, parser.CurrentByteIndex, label))
        if scopes is not None:
            # A panel name in the review is not an XML selector. Anonymous groups
            # still count as distinct contexts, even when no ID can select them.
            groups = [item for item in stack if item[0] == "g"]
            nearest = groups[-1][4] if groups else None
            choices = tuple(item[3] for item in groups if item[3])
            scopes[begin] = (nearest, choices + ((label_id,) if label_id else ()))

    parser.StartDoctypeDeclHandler = doctype
    parser.EntityDeclHandler = parser.ExternalEntityRefHandler = parser.ProcessingInstructionHandler = reject
    parser.StartCdataSectionHandler = reject
    parser.XmlDeclHandler = lambda version, encoding, standalone: require(
        not encoding or encoding.lower() in ("utf-8", "utf8"), invalid)
    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.CharacterDataHandler = content
    parser.CommentHandler = lambda _: reject() if stack and stack[-1][0] in ("text", "style") else None
    try:
        parser.Parse(raw, True)
    except expat.ExpatError:
        raise ValueError(invalid) from None
    require(all(ids.get(target) in {"path", "rect", "ellipse", "circle", "line", "polygon", "polyline"}
                for target in uses), invalid)
    return labels


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON field / JSON 字段重复")
        result[key] = value
    return result


def read_source(path):
    require(path.suffix.lower() in FORMATS and not path.is_symlink() and path.is_file(),
            "Expected a regular plotting or manuscript text file / 仅支持常规绘图或稿件文本文件")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(0 < len(raw) <= LIMIT and b"\x00" not in raw, "Check source type or size / 检查源文件格式和大小")
    text = raw.decode("utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    body = text.replace(eol, "\n")
    require("\r" not in body and body.count("\n") == text.count(eol),
            "Mixed or unsupported line endings / 混用或不支持的换行符")
    return body.encode("utf-8"), eol


def plan_edits(paths, plan):
    """Match every edit against the original, never against an earlier replacement."""
    require(type(plan) is list and 1 <= len(plan) <= 250, "Expected 1–250 edits / 需提供 1 至 250 项改动")
    require(1 <= len(paths) <= 24, "Expected 1–24 source files / 需提供 1 至 24 份源文件")
    names = [unicodedata.normalize("NFC", path.name).casefold() for path in paths]
    require(len(set(names)) == len(names), "Use distinct file names / 源文件名不得重复")
    # Never read paths from JSON. Each basename must identify one explicit command-line input.
    sources = {path.name: read_source(path) for path in paths}
    scopes = {name: {} for name in sources if Path(name).suffix.lower() == ".svg"}
    labels = {name: svg_labels(sources[name][0], scopes[name]) for name in scopes}
    grouped = {name for name, by_position in scopes.items()
               if len({item[0] for item in by_position.values()}) > 1}
    edits = {name: [] for name in sources}
    points, panels, rows = {}, {}, []
    for i, job in enumerate(plan, 1):
        prefix = f"Edit {i} / 第 {i} 项 "
        require(type(job) is dict and set(job) in (FIELDS, FIELDS | {"svg_id"}) and
                all(isinstance(v, str) and v.strip() and "\x00" not in v for v in job.values()),
                prefix + "check file, point, panel, old, new / 核对五个非空字段")
        name, point, panel = job["file"], job["point"], job["panel"]
        require(name in sources, prefix + "unknown input / 文件未列入输入")
        require(all(label.isprintable() and len(label) <= 180 for label in (point, panel)),
                prefix + "invalid point or panel / 意见或面板标记无效")
        selector = job.get("svg_id")
        if selector is not None:
            require(name in scopes and len(selector) <= 180 and selector.isprintable()
                    and not re.search(r"\s", selector),
                    prefix + "invalid svg_id or wrong file type / SVG 标识或文件类型不符")
        old, new = job["old"], job["new"]
        require(old != new and all("\r" not in s and "\ufeff" not in s for s in (old, new)),
                prefix + "unchanged text or invalid line ending / 没有变更或换行无效")
        body, _ = sources[name]
        if name in labels:
            key = unicodedata.normalize("NFC", " ".join(old.split()))
            matches = labels[name].get(key, [])
            if selector is not None:
                matches = [m for m in matches if selector in scopes[name][m[0]][1]]
            else:
                require(name not in grouped, prefix +
                        "multiple SVG groups, specify an existing svg_id / 含多个文字组，请指定已有的 svg_id")
            require(len(matches) == 1 and old == matches[0][2] and new.isprintable(), prefix +
                    "select one unique plain SVG text label / 请选择唯一的 SVG 纯文字标签")
            start, stop, _ = matches[0]
            new = escape(new)
        else:
            needle = old.encode("utf-8")
            start = body.find(needle)
            require(start >= 0, prefix + "old text absent / 未找到原文")
            require(body.find(needle, start + 1) < 0,
                    prefix + "ambiguous match, include nearby text / 原文不唯一，请加上下文")
            stop = start + len(needle)
            check_callout(old, body, start, stop, prefix)
        edits[name].append((start, stop, new.encode("utf-8"), i))
        rows.append({"edit": i, "source": list(sources).index(name) + 1,
                     "point": points.setdefault(point, len(points) + 1),
                     "panel": panels.setdefault(panel, len(panels) + 1),
                     "original_line": 1 + body.count(b"\n", 0, start)})
        if name in labels:
            rows[-1]["svg_id_matched"] = selector is not None
    outputs = {}
    for name, changes in edits.items():
        require(changes, "An input has no planned edits / 有输入文件未安排修改")
        body, eol = sources[name]
        parts, end = [], 0
        for start, stop, new, number in sorted(changes):
            require(start >= end, f"Overlapping edits at {number} / 第 {number} 项与其他改动重叠")
            parts.extend((body[end:start], new))
            end = stop
        parts.append(body[end:])
        outputs[name] = b"".join(parts).replace(b"\n", eol.encode("ascii"))
        if name in labels:
            svg_labels(outputs[name])
    return outputs, rows


def save_copies(folder, outputs):
    require(not folder.exists() and not folder.is_symlink(),
            "Choose a new directory / 请使用尚不存在的目录")
    folder.mkdir(mode=0o700)
    for name, content in outputs.items():
        with open(folder / name, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
            stream.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+", help="Explicit UTF-8 files. Supply edits as a JSON list on stdin.")
    parser.add_argument("--out-dir", type=Path, help="Write copies to a new directory. Default is a preview.")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(PLAN_LIMIT + 1)
        require(len(raw) <= PLAN_LIMIT, "Plan too large / 改动清单过大")
        plan = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        outputs, rows = plan_edits(args.sources, plan)
        if args.out_dir is not None:
            save_copies(args.out_dir, outputs)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("Check UTF-8 and JSON structure / 检查 UTF-8 编码和 JSON 格式")
    except OSError:
        parser.error("File operation failed. Discard incomplete output / 读写失败，请勿使用不完整输出")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"mode": "copies_written" if args.out_dir else "preview",
                      "sources": len(outputs), "edits": rows, "executed": False,
                      "export_checked": False, "scientific_content_verified": False}))


if __name__ == "__main__":
    main()
