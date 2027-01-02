"""Draft local inline revisions for plain English passages. / 为英文纯文本初拟局部修订标记。

Standard output contains manuscript text. Keep it private. Review every proposed mark.
输出含稿件文字，留在本地。逐处核对用词与标记。
"""
import argparse
from difflib import SequenceMatcher
from html.parser import HTMLParser
import json
import re
import sys

LIMIT = 256 * 1024
PUNCT = r"[,.:;!?]"
COMPARISON = re.compile(r"^(?:[<>≤≥]=?|=|±|[-−+])$")
NUMBER = re.compile(r"[+\-−]?(?:\d|\.\d)")
UNSAFE = re.compile(r"[*~`\\_\[\]$|]|</?[A-Za-z!]|&[#A-Za-z0-9]+;|^(?:>|#|[-+]\s|\d+[.)]\s)")


def require(valid):
    if not valid:
        raise ValueError("Use short plain passages or mark by hand / 请用简短纯文本或手工标记")


def fields(entries):
    require(len(entries) == len(dict(entries)))
    return dict(entries)


def tidy(text):
    text = re.sub(r"\s+([,.:;!?])(?=\s|$)", r"\1", " ".join(text.split()))
    return re.sub(r"(?<=[(\[]) +| +(?=[)\]])", "", text)


# Restrict projections to transparent inline text. This is not a Markdown engine.
# 只接受能明确还原的行内文本，实际渲染另核。
APPROX = re.compile(r"(?<![\w~\\])~(?= ?[+\-−]?(?:\d|\.\d))")
TAG = re.compile(r"\\[~<>]|~~|\*\*|[\\~*]")
COMPLEX = re.compile(r"`|<!--|</?[A-Za-z!]|&[#A-Za-z0-9]+;|\]\s*\(|\[\^|^\s*(?:\x23+ |>|[-+]\s|\d+[.)]\s)")


def combine(fragments):
    """Plain old and accepted readings, preserving signs and case. / 原文与接受稿。"""
    old, new, changes = [], [], []
    for kind, text in fragments:
        if kind != "**":
            old.append(text)
        if kind != "~~":
            new.append(text)
        if kind:
            changes.append((kind, text))
    return tidy("".join(old)), tidy("".join(new)), changes


def parse_line(s):
    require(isinstance(s, str) and len(s) <= 16384 and "\n" not in s and "\r" not in s)
    require(not COMPLEX.search(s))
    # Angle-bracket runs can absorb intervening marks in some Markdown renderers.
    # 大小于号之间的修订标记可能被吞掉。应转义，另查实际渲染。
    require(not re.search(r"(?<!\\)<[^<>]*(?:~~|\*\*)[^<>]*(?<!\\)>",s))
    fragments, current = [], []
    start, opening, cursor = 0, "", 0
    for match in TAG.finditer(s):
        current.append(s[cursor:match.start()])
        token = match[0]
        cursor = match.end()
        if token in (r"\~", r"\<", r"\>"):
            current.append(token[-1])
            continue
        require(token in ("~~", "**"))
        text = "".join(current)
        if not opening:
            pos = match.start()
            require(pos == 0 or s[pos-1].isspace() or s[pos-1] in "([{\"'“‘（【")
            fragments.append(("", text))
            opening, start = token, cursor
        else:
            require(token == opening and match.start() > start and text.strip() == text and
                    any(c.isalnum() for c in text))
            require(cursor == len(s) or s[cursor].isspace() or s[cursor] in ")]}\"'.,:;!?。！？’，：；、”）】")
            fragments.append((opening, text))
            opening = ""
        current.clear()
    require(not opening)
    current.append(s[cursor:])
    fragments.append(("", "".join(current)))
    return combine(fragments)


def readings(text):
    rows = [parse_line(s) for s in text.split("\n")]
    require(any(z[2] for z in rows))
    return tuple(" ".join(q[i] for q in rows if q[i]) for i in (0,1))


def scan(text):
    """Suspicious physical lines only, not evidence of correct display. / 标记疑点行。"""
    inspect = []
    for i, line in enumerate(text.split("\n"), 1):
        if "~" not in line and "**" not in line and not re.search(r"</?(?:ins|del|s|strike|strong)\b",line,re.I):
            continue
        try:
            # Headers and list markers are outside the text being checked.
            parse_line(re.sub(r"^\s*(?:\x23{1,6}|[-+*]|\d+[.)])\s+", "", line))
        except ValueError:
            inspect.append(i)
    return inspect


def wide_deletion(text):
    """Clues that an edit may have swallowed a neighbouring object. / 提示可能误删相邻对象。"""
    # A callout alone is normal. A caption-like heading inside prose needs a second look.
    # 正文提及表号很常见，夹在句中的题注样文字则需看原页。
    return (len(text.split()) > 80 or len(text) > 600 or
            bool(re.search(r"(?i)(?:\b(?:table|fig(?:ure)?\.?)\s*[A-Z]?\d+[a-z]?|[图表]\s*\d+)"
                           r"\s*[.:：。]\s*(?=[^\s\d])|\bpage\s+\d+\s+of\s+\d+\b", text)))


def deletion_lines(text):
    """Physical lines for source review. Syntax and rendering have separate checks."""
    return [n for n, line in enumerate(text.split("\n"), 1)
            if "~~" in line and any(wide_deletion(s) for s in re.findall(r"~~(.+?)~~", line))]


def source_findings(old, blocks):
    """Find the whole old reading within one independent passage. Never concatenate blocks."""
    require(type(blocks) is list and 1 <= len(blocks) <= 64)
    require(all(type(t) is str and 0 < len(t) <= 16384 and t.strip() and
                all(c.isprintable() or c in "\t\r\n\u00a0\u202f" for c in t) and
                not re.search(r"\n[ \t\r]*\n", t) for t in blocks))
    needle = tidy(old)
    if not needle:
        return []
    # Reject a match inside a different identifier or a longer number.
    # 数字或标识符内部的一部分不能单独证明删文有出处。
    left = r"(?<!\w)" if re.match(r"\w", needle[0]) and needle[0].isascii() else ""
    right = r"(?!\w)" if re.match(r"\w", needle[-1]) and needle[-1].isascii() else ""
    if needle[0].isdigit():
        left += r"(?<![.,+−-])"
    if needle[-1].isdigit():
        right += r"(?![.,]\d)"
    pattern = re.compile(left + re.escape(needle) + right)
    count = 0
    for block in blocks:
        for _ in pattern.finditer(tidy(block)):
            count += 1
            if count > 1:
                return ["ambiguous_original_location"]
    return [] if count else ["original_not_in_one_block"]


class Fragment(HTMLParser):
    """Read the output of a trusted local renderer, never execute or fetch. / 仅读本地渲染片段。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wrapper = self.closed = False
        self.tag = ""
        self.parts = []
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        require(not self.tag and not self.closed and not attrs)
        if tag == "p":
            require(not self.wrapper and not self.parts)
            self.wrapper = True
        else:
            require(tag in ("del", "strong"))
            self.tag = tag

    def handle_data(self, text):
        require(not self.closed or not text.strip())
        if self.tag:
            self.buffer.append(text)
        else:
            self.parts.append(("", text))

    def handle_endtag(self, tag):
        if tag == "p":
            require(self.wrapper and not self.closed and not self.tag)
            self.closed = True
        else:
            require(tag == self.tag and self.buffer)
            self.parts.append(("~~" if tag == "del" else "**", "".join(self.buffer)))
            self.tag = ""
            self.buffer.clear()

    def reject(self, *args):
        raise ValueError("Unsupported HTML / 需核对渲染页面")

    handle_comment = handle_decl = handle_pi = unknown_decl = handle_startendtag = reject

    def extract(self, text):
        require(type(text) is str and len(text) <= 32768 and text.strip() and "<!" not in text)
        self.feed(text.strip())
        self.close()
        require(not self.tag and self.closed == self.wrapper)
        return combine(self.parts)


def inspect_pair(item):
    """Compare text content, not file identity. No full-text output. / 核对文字与标记，不输出原文。"""
    require(type(item) is dict and {"old", "new", "marked"} <= set(item) <=
            {"old", "new", "marked", "html", "source_blocks"})
    for key in ("old", "new", "marked"):
        value = item[key]
        require(type(value) is str and len(value) <= 16384 and value.isprintable())
    require(item["old"] or item["new"])
    issues = []
    if "source_blocks" in item:
        issues.extend(source_findings(item["old"], item["source_blocks"]))
    if deletion_lines(item["marked"]):
        issues.append("inspect_deletion_extent")
    projected = None
    try:
        projected = parse_line(item["marked"])
    except ValueError:
        issues.append("unsafe_inline_marks")
    if projected:
        for i,key in enumerate(("old", "new")):
            if projected[i] != tidy(item[key]):
                issues.append("intended_" + key + "_differs")
    if "html" not in item:
        issues.append("unverified_render")
    else:
        try:
            observed = Fragment().extract(item["html"])
        except (ValueError, AssertionError):
            issues.append("inspect_render_manually")
        else:
            for i,key in enumerate(("old", "new")):
                if observed[i] != tidy(item[key]):
                    issues.append("rendered_" + key + "_differs")
            if projected and projected[2] != observed[2]:
                issues.append("rendered_marks_differ")
    return dict(findings=issues, render_supplied="html" in item, meaning_verified=False,
                source_blocks_supplied="source_blocks" in item, source_layout_verified=False,
                manual_review_required=True)


def tokens(text):
    require(type(text) is str and len(text) <= 6000 and text.isprintable() and
            text == tidy(text) and not UNSAFE.search(APPROX.sub("", text)))
    words = re.sub(r"([,.:;!?])(?=\s|$)", r" \1", text).split()
    # Keep stand-alone signs and comparisons with the affected value.
    result = []
    for word in words:
        if result and (COMPARISON.fullmatch(result[-1]) or result[-1] == "~") and NUMBER.match(word):
            result[-1] += " " + word
        else:
            result.append(word)
    require(len(result) <= 650)
    return result


def render(old, new):
    left, right = tokens(old), tokens(new)
    require(left or right)
    pieces = []
    for op, a, b, c, d in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if op == "equal":
            pieces.extend(left[a:b])
            continue
        for part, marker in ((left[a:b], "~~"), (right[c:d], "**")):
            if part:
                selection = tidy(" ".join(part))
                # Ambiguous punctuation-only markup may render as literal delimiters.
                require(any(ch.isalnum() for ch in selection))
                pieces.append(marker + selection + marker)
    marked = tidy(" ".join(pieces))
    if "~" in old or "~" in new:
        def escaped(piece):
            if piece.startswith(("~~", "**")):
                return piece[:2] + piece[2:-2].replace("~", r"\~") + piece[-2:]
            return piece.replace("~", r"\~")
        marked = tidy(" ".join(map(escaped, pieces)))
    if "<" in marked and ">" in marked:
        marked = marked.replace("<", r"\<").replace(">", r"\>")
    original, revised, _ = parse_line(marked)
    require(original == old and revised == new)
    return marked


def mark_pairs(items):
    require(type(items) is list and 1 <= len(items) <= 128)
    result = []
    for item in items:
        require(type(item) is dict and set(item) == {"old", "new"})
        result.append(render(item["old"], item["new"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true", help="Compare old/new/marked and optional rendered html / 核对两版和可选渲染片段")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read(LIMIT + 1)
        require(len(data) <= LIMIT)
        pairs = json.loads(data.decode("utf-8-sig"), object_pairs_hook=fields)
        if args.inspect:
            require(type(pairs) is list and 1 <= len(pairs) <= 128)
            rows = [inspect_pair(item) for item in pairs]
            print(json.dumps(dict(checks=rows, flagged_pairs=[i for i,r in enumerate(rows,1) if r["findings"]],
                                  manual_review_required=True), indent=2))
            return
        result = mark_pairs(pairs)
    except (ValueError, UnicodeError, RecursionError):
        parser.error("Check old/new pairs. Mark complex text or punctuation by hand / 核对两版文字，复杂格式及标点请手工标记")
    sys.stdout.buffer.write(("\n\n".join(result) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
