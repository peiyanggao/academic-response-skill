"""Page evidence and tentative headings. / 逐页证据和待复核的标题线索。"""
import re
import unicodedata
from collections import Counter
from html.parser import HTMLParser

from .store import sha
from .scan import xml_text

PARSER = "page-v3"
LOW = 40
VERSION = re.compile(r"^(?:version|round|revision)\s*([0-9]+)\s*[:.]?$", re.I)
REVIEW = re.compile(r"^(?:reviewer|referee)\s*:?\s*#?\s*(\d+)(?![\d.])(?=\s|:|$|\()", re.I)
GROUP = re.compile(r"^(?:reviewer|referee)s?['’]?\s+(?:comments?|reports?)(?: on the (.*?))?\s*:?$", re.I)
EDITOR = re.compile(r"^(?:decision letter|editor(?:ial|['’]s)? (?:letter|comments?)|letter from the editor|decision on article)\b", re.I)
ANSWER = re.compile(r"^(?:authors?['’]?\s+(?:rebuttals?|responses?|repl(?:y|ies))|rebuttal(?: letter)?(?:(?: #?\d+)?\s*[:.]?$)|"
                    r"review responses|point.by.point (?:responses?|repl(?:y|ies)|answer)|responses? (?:to|for) (?:the )?"
                    r"(?:individual |comments from )?(?:reviewers?|referees?|editors?))\b", re.I)
REPLY = re.compile(r"^(?:(?:authors?['’]?|our)\s+)?(?:response|reply|answer|rebuttal)\s*(?:#?\s*(\d+(?:\.\d+)*))?\s*[:：]", re.I)
POINT = re.compile(r"^(?:(?:major |minor )?(?:comment|point|question|concern|Q)\s*#?\s*)?"
                   r"\(?([1-9]\d{0,2}(?:\.\d{1,2}){0,2})[.)：:](?:[ \t]+|$)", re.I)
LICENSE = re.compile(r"^to view a copy of this licen[cs]e, visit https?://creativecommons\.org", re.I)


class Plain(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "noscript", "template"):
            self.skip += 1
        if tag in ("br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "section"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("style", "script", "noscript", "template") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def page_text(path):
    if path.suffix.lower() == ".pdf":
        import pypdfium2 as pdf
        with pdf.PdfDocument(path) as doc:
            for i in range(len(doc)):
                page = doc[i]
                try:
                    tp = page.get_textpage()
                    try:
                        yield tp.get_text_bounded().replace("\r\n", "\n").replace("\r", "\n")
                    finally:
                        tp.close()
                finally:
                    page.close()
        return
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".xml":
        text = xml_text(text)
    if path.suffix.lower() in (".htm", ".html"):
        cleaner = Plain()
        cleaner.feed(text)
        cleaner.close()
        text = "".join(cleaner.parts)
    yield text


def revision(line):
    m = re.search(r"\b(initial|first|second|third|fourth|fifth)\s+(?:revision|version|comments?)\b", line, re.I)
    return m.group(0).lower() if m else ""


class Headings:
    """A quoted reviewer in a rebuttal is not another report.
    作者信中引用的审稿人标题不能视为新报告。
    """
    def __init__(self, kind):
        self.section = {"author_response": "author_section", "decision_letter": "editor"}.get(kind, "unknown")
        self.round = self.speaker = self.point = ""
        self.author = kind == "author_response"
        self.separate_reply = self.author
        self.after_license = False

    def mark(self, line):
        line = unicodedata.normalize("NFKC", line).strip()
        if not line:
            return False
        if self.after_license:
            self.after_license = False
            self.round = self.speaker = self.point = ""
            self.section = "boundary"
            self.author = True
        if LICENSE.match(line):
            self.after_license = True
            return False
        v, group = VERSION.match(line), GROUP.match(line)
        reviewer, reply, point = REVIEW.match(line), REPLY.match(line), POINT.match(line)
        if v:
            self.round, self.speaker, self.point = line.rstrip(":."), "", ""
            self.section, self.author = "version", self.separate_reply
        elif group and not self.separate_reply and (not self.author or group.group(1)):
            self.section, self.author = "review_header", False
            self.speaker = self.point = ""
            self.round = revision(line) or self.round
        elif EDITOR.match(line) and len(line) < 120:
            if re.match("(?i)^decision (?:letter|on article)", line):
                self.author = self.separate_reply
                self.round = revision(line) or ("" if "," in line else self.round)
            self.speaker, self.point = "editor", ""
            self.section = "quoted_editor" if self.author else "editor"
        elif reply:
            self.section, self.author = "reply", True
            self.point = reply[1] or self.point
        elif ANSWER.match(line) and len(line) < 120:
            self.section, self.author = "author_section", True
            self.speaker = self.point = ""
            self.round = revision(line) or (line.rstrip(":") if re.fullmatch(r"(?i)rebuttal(?: letter)? \d+:?", line) else "")
        elif reviewer:
            self.speaker, self.point = "R" + reviewer[1], ""
            self.section = "quoted_reviewer" if self.author else "reviewer"
        elif point and len(line) > 2 and self.section not in ("unknown", "version", "boundary"):
            self.point = point[1]
            if self.author:
                self.section = "quoted_point" if self.speaker else "author_section"
            elif self.speaker and self.speaker != "editor":
                self.section = "reviewer"
        else:
            return False
        return True

    def split(self, page, text):
        """Store literal spans and exclusive character offsets, one page at a time.
        保存页内原文及结束字符偏移，按页处理。
        """
        start = offset = 0
        state = self.speaker, self.round, self.point, self.section
        for line in text.splitlines(keepends=True):
            marked = self.mark(line)
            current = self.speaker, self.round, self.point, self.section
            if marked or current != state:
                if text[start:offset].strip():
                    yield (page, offset, *state, text[start:offset])
                start, state = offset, current
            offset += len(line)
        if text[start:].strip():
            yield (page, len(text), *state, text[start:])


def extract_one(lib, doc):
    path = lib.path_for(doc["origin"], doc["path"])
    digest = doc["sha256"]
    if sha(path) != digest:
        raise ValueError("rescan_required")
    parser = Headings(doc["role"])
    seq = pages = 0
    with lib.db:
        for table in ("segments", "pages", "failures", "extracted"):
            lib.db.execute("DELETE FROM " + table + " WHERE sha256=?", (digest,))
        for pages, raw in enumerate(page_text(path), 1):
            chars = sum(c.isalnum() for c in raw)
            lib.db.execute("INSERT INTO pages VALUES (?,?,?,?)", (digest, pages, raw, chars))
            if doc["role"] != "publication":
                for span in parser.split(pages, raw):
                    seq += 1
                    lib.db.execute("INSERT INTO segments VALUES(?,?,?,?,?,?,?,?,?)", (digest, seq, *span))
        if not pages or pages != doc["pages"] or sha(path) != digest:
            raise ValueError("rescan_required")
        lib.db.execute("INSERT INTO extracted VALUES(?,?,?)", (digest, PARSER, pages))
    return pages, seq


def extract(lib, limit=None):
    if limit is not None and limit < 1:
        raise ValueError("Positive batch size required / 批量应为正数")
    db = lib.db
    stats = Counter()
    jobs = db.execute("""SELECT d.* FROM documents d JOIN active_docs a USING(doi,role,sha256)
                          LEFT JOIN extracted x USING(sha256) LEFT JOIN failures f USING(sha256)
                          WHERE d.status='ok' AND (x.sha256 IS NULL OR x.extractor!=? OR f.sha256 IS NOT NULL)
                          ORDER BY f.sha256 IS NOT NULL, d.doi, d.role='publication', d.origin DESC, d.path""",
                      (PARSER,)).fetchall()
    seen = set()
    for doc in jobs:
        digest = doc["sha256"]
        if digest in seen:
            continue
        seen.add(digest)
        if limit is not None and stats["attempted"] >= limit:
            stats["pending"] += 1
            continue
        stats["attempted"] += 1
        try:
            pages, seq = extract_one(lib, doc)
        except (ValueError, OSError, UnicodeError, RuntimeError) as exc:
            stats["failed"] += 1
            with db:
                reason = str(exc) if str(exc) == "rescan_required" else type(exc).__name__
                db.execute("INSERT OR REPLACE INTO failures VALUES(?,?)", (digest, reason))
            continue
        stats.update({"pages": pages, "segments": seq, "succeeded": 1})
    return dict(stats)
