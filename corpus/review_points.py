"""Index review sources before looking for replies. Never return manuscript text.

先登记来信，再找回信。一个片段未必是一个独立要求。原文和分段结果都留在本机。
"""
from bisect import bisect_right
from dataclasses import dataclass, field
import re

from .linkage import notice_ranges
from .pairing import normalize


@dataclass
class Source:
    pages: list = field(repr=False)
    starts: list
    lines: list = field(repr=False)
    text: str = field(repr=False)

    @classmethod
    def read(cls, blocks):
        if not isinstance(blocks, (list, tuple)) or not blocks or any(not isinstance(s, str) for s in blocks):
            raise ValueError("Supply the entire ordered list of pages or paragraphs")
        pages, starts, lines = [], [], []
        base = 0
        for block in blocks:
            parts = [s for s in map(normalize, block.splitlines()) if s]
            page = " ".join(parts)
            starts.append(base)
            pages.append(page)
            pos = base
            for s in parts:
                lines.append((pos, s))
                pos += len(s) + 1
            base += len(page) + 1
        return cls(pages, starts, lines, "\n".join(pages))

    def position(self, offset):
        """1-based page/paragraph and 0-based character. End coordinates are exclusive."""
        if not 0 <= offset <= len(self.text):
            raise ValueError("Outside the source")
        page = bisect_right(self.starts, offset)
        return [page, offset - self.starts[page - 1]]

    def absolute(self, po):
        page, off = po
        if not 1 <= page <= len(self.pages) or not 0 <= off <= len(self.pages[page-1]):
            raise ValueError("Invalid source location")
        return self.starts[page-1] + off

    def locate(self, start, stop):
        return [self.position(start), self.position(stop)]


# A journal may interleave reports and replies, or collect all replies at the end.
# Only a new report/decision can leave an author section. A quoted reviewer heading cannot.
_NUMBER = r"(?:initial|original|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th)?)"
_VERSION = re.compile(r"^version\s*(\d+)\s*[:：](?=\s*$|\s*(?:decision|review(?:er)?s?|referees?|round)\b)", re.I)
_REPORT = re.compile(r"^(?:reviewer |referee )?reports? on (?:the )?(" + _NUMBER + r") (?:version|submission|revision|manuscript)\s*[:：]?", re.I)
_DECISION = re.compile(
    r"^(?:(?:final|initial|first(?: revision)?|second(?: revision)?|third(?: revision)?) )?decision letter"
    r"(?:\s*[,(:：]|$)|^decision on (?:article|letter|manuscript|brief communication|review|resource|analysis|matters arising|report)\b", re.I)
_AUTHOR = re.compile(
    r"^(?:\d{1,3} )?(?:authors?[’']?(?:s)?\s+(?:rebu[tf]tals?|responses?)\s*(?:to\s+(?:the\s+)?(?:ini[tf]ial|original|"
    r"first|second|third|fourth|fifth|sixth|seventh|eighth|final|referee|reviewer|editor)|,\s*\w+|letter\b)"
    r"|rebuttal\s*#?\s*\d+\s*[:.]?$|author\s+rebuttals?\s*[:：]?$|rebuttal letter\s*[:：]?$)", re.I)
_LETTER = re.compile(r"^(?:(?:open|joint|external|peer) )?(?:referee|reviewer)s?[’']? (?:reports?|comments?)\s*[:：]?\s*$", re.I)
_SPEAKER = re.compile(
    r"^(?:\d{1,3} )?(?:comments (?:from|by) )?(?:referee|reviewer|reviewing editor|审稿人)\s*(?:(?:n[ro]\.?|number)\s*)?#?\s*"
    r"(\d{1,3}|[IVX]{1,4}|[A-G])(?=\s*[(（:：.　-]|\s*$)", re.I)
_ROLE = re.compile(r"^\s*(?:[(（]?(?:remarks? (?:to|on)|report for|comments? (?:to|for)|comment[s]?$)|"
                   r"[:：]?\s*(?:remarks? to|comments? to))", re.I)
_LEGAL = re.compile(r"^to view a copy of this licen[sc]e\b|^https?://creativecommons.org/licenses/by/4\.0/?\.?$", re.I)
_TITLE = re.compile(r"^(?:peer review (?:file|information)|reviewer comments (?:&|and) (?:decisions|author rebuttals))\s*:?$", re.I)
_RESPONSE = re.compile(r"^(?:\d{1,3} )?(?:(?:our |authors?[’']?s? )?(?:point.by.point )?(?:reply|replies|responses?) "
                       r"to (?:the )?(?:reviews?|reviewers?|referees?|editor)\b|(?:authors?[’']?s? )?response\s*[:：])", re.I)
_REVIEW_MARK = re.compile(r"^(?:[(（]?(?:remarks? to the authors?|remarks? on code availability|report for the authors?"
                          r"|comments? to the authors?)\b[^:：]{0,50}[:：]?\s*$)", re.I)
_META = re.compile(r"^\s*(?:\d{1,4}|(?:page )?\d{1,4}\s*(?:of|/)\s*\d{1,4}|"
                   r"open access this (?:peer review )?file is licensed.*|https?://creativecommons\.org/licenses/.*)$", re.I)
_LEVEL = re.compile(r"^(?:(?:major|minor|main|general|specific|additional|technical|further|other|essential|detailed)"
                    r" (?:concerns?|points?|issues?|comments?|suggestions?|revisions?|questions?|remarks?|requests?)"
                    r"(?: to (?:the )?authors?)?|summary|recommendations?)\s*[:：.]*$", re.I)
_LABEL = re.compile(
    r"^(?:(?:major |minor |reviewer |referee )?(?:comment|point|question|concern|issue|request)(?:\s+#?\s*|#\s*|(?=\d))"
    r"(?P<name>\d+(?:[.-]\d+)*(?-i:[a-z])?|[a-z](?=[:.)]))(?=\W|$)\s*[:.）):\-–—]?|"
    r"(?P<num>\d{1,3}(?:\.\d{1,3})*[a-z]?|[a-z]|[ivx]{2,5})[.)、:：](?!\d)(?=\s|\D|$)|"
    r"(?P<bracket>[(（\[]\s*(?:\d{1,3}(?:\.\d+)*(?-i:[a-z])?|[a-z]|[ivx]{2,5})\s*[)）\]])|"
    r"(?P<bullet>[-–—*•●○▪◦‣►·◆➢])(?=\s|$)|"
    r"(?P<zh>第[一二三四五六七八九十\d]+[条问点项]))", re.I)
_INLINE = re.compile(r"(?:(?<=[.;:?!。！？；])\s+|(?<=[?!;。！？；])|(?<=\s)(?=[(（]))"
                     r"(?=(?:(?:comment|point|question|issue)\s*#?\d+[:.)]|\d{1,3}[.)、](?=\s+[A-Z]|\s*[\u4e00-\u9fff])|"
                     r"[(（](?:\d{1,2}|[a-z]|[ivx]{2,5})[)）](?=\s+[a-z])|[•●▪] ))", re.I)
_CUE = re.compile(
    r"[?？]|\b(?:please|should|must|shall|need(?:s|ed)? to|ought to|necessary to|it is essential|i ask|we ask|"
    r"(?:i|we) (?:would )?(?:like|recommend|suggest|request|urge|encourage|wonder)|"
    r"would (?:be (?:helpful|useful|good|important|better|interesting)|like to)|"
    r"(?:can|could|would|will) (?:the authors?|they|you)|(?:authors?|manuscript|paper) (?:could|need(?:s)?|might|have to)|"
    r"(?:more|additional|further) (?:details?|data|controls?|evidence|information|analysis|analyses) (?:are|is) (?:needed|required))\b|"
    r"请|能否|为什么|建议|应当|需要说明|请问|可否", re.I)
_IMP = (r"(?:add|address|adjust|amend|analy[sz]e|assess|avoid|change|check|cite|clarify|compare|confirm|consider|correct|"
        r"define|demonstrate|describe|detail|discuss|distinguish|document|edit|elaborate|ensure|estimate|evaluate|expand|"
        r"explain|give|identify|include|indicate|justify|label|list|make|mention|modify|outline|perform|present|provide|"
        r"quantify|reconcile|remove|rename|repeat|replace|report|revise|show|specify|state|supply|test|update|validate|verify)")
_DIRECT = re.compile(r"^(?:please |also |(?:first|second|third)(?:ly)?,? )*"+_IMP+r"\b", re.I)
_DUBIOUS = re.compile(
    r"\b(?:unclear|uncertaint\w*|confus\w*|unconvinc\w*|incorrect\w*|questionable|misleading|problem\w*|errors?|"
    r"lack\w*|limitation\w*|missing|insufficient\w*|uncertain|inadequate|ambiguous|concern\w*|overstat\w*|"
    r"unsupported|bias\w*|discrepanc\w*|inconsisten\w*|incomplete|not|never|cannot|can't|don't|doesn't|"
    r"too (?:strong|high|low|vague|small)|why|whether|rather than|however|unfortunately|fail\w*|unclear|wrong|hard to)\b|"
    r"不清楚|缺失|不足|有误|不充分|有待", re.I)
_NO_MORE = re.compile(r"\b(?:no (?:further |additional |other )?(?:comments?|concerns?|issues?|questions?|suggestions?|"
                      r"objections?)|fully (?:satisfied|addressed)|all (?:my |our )?(?:questions|points|concerns|"
                      r"comments) (?:have been |were |are )?(?:adequately |satisfactorily )?addressed)\b|无其他意见", re.I)
_SPLIT = re.compile(
    r"[;；。！？!?]+(?:[”’\"']*)|[.](?=\s+(?:[“\"'‘(]*[A-Z\d]|[\u4e00-\u9fff]))"
    r"|(?:,\s*|\s+)(?=(?i:(?:and|also|as well as|but)\s+(?:also\s+|please\s+)?" + _IMP + r"\b|"
    r"and (?:why|how|whether|what|which|when|where)\s+(?:do |did |does |is |are |was |were |can |could |the )))"
    r"|[，,](?=(?:另请|也请|并请|同时请|请再|请说明|请解释))")
_ABBR = re.compile(r"(?:\b(?:e\.g|i\.e|et al|figs?|dr|prof|mr|ms|eqs?|refs?|vs|no|supp|suppl|pp?|table|vol|"
                   r"[a-z])|(?:\b[a-z]\.){1,3}[a-z])$", re.I)


def _strip(text, a, b):
    while a < b and text[a].isspace():
        a += 1
    while b > a and text[b-1].isspace():
        b -= 1
    return a, b


def _tag(body):
    metadata = _META.fullmatch(body) and not re.search(r"[?？]|\bplease\b|请|能否", body, re.I)
    if metadata or _TITLE.fullmatch(body) or _LEVEL.fullmatch(body) or _REVIEW_MARK.fullmatch(body):
        return "heading"
    if _NO_MORE.search(body) and not re.search(r"(?i)\b(?:but|except|however|still|apart from)\b|[?？]|但|除", body) and not _CUE.search(body):
        return "acknowledgment"
    if _CUE.search(body) or _DIRECT.search(re.sub(r"^(?:and|also|but|as well as) +", "", body, flags=re.I)):
        return "request"
    if _DUBIOUS.search(body):
        return "concern"
    return "context"


def _style(src):
    """Use the earliest explicit document heading, never a cited software version."""
    fallback = "unknown"
    for _, line in src.lines:
        if _REPORT.match(line):
            return "reports"
        if _VERSION.match(line):
            return "versions"
        if _DECISION.match(line):
            fallback = "letters"
        if _AUTHOR.match(line) and fallback == "unknown":
            fallback = "rebuttals"
    return fallback


def _headers(src, relocated):
    """Move verified, out-of-order title events, not the underlying characters."""
    additions = {}
    ignored = set()
    for p, start, end, kind in relocated:
        a = src.absolute([p, start])
        b = src.absolute([p, end])
        name = src.text[a:b]
        rules = {"reply": _AUTHOR, "report": _REPORT, "version": _VERSION, "decision": _DECISION}
        if start <= 0 or end <= start or kind not in rules or not rules[kind].match(name):
            raise ValueError("Unverifiable page title")
        additions.setdefault(src.starts[p-1], []).append(name)
        ignored.add(a)
    for pos, line in src.lines:
        for name in additions.get(pos, ()):
            yield pos, name
        if pos not in ignored:
            yield pos, line


_REPLY_CUE = re.compile(r"(?:^|\s)(?:(?:author[s’']* |our )?(?:answer|response|reply)\s*[:：]|"
                        r"we (?:thank|appreciate|agree|have (?:now |added|replaced|also |performed|corrected|revised))|"
                        r"thank you for (?:the|this|your)|we are grateful)", re.I)


_INTERLEAVED = re.compile(
    r"^(?:(?:our|authors?[’']?s?) )?(?:response|answer|reply|回复|答复)"
    r"(?: (?:to )?(?:comment |point )?#?\d{1,3})?\s*[:：]", re.I)
_ROUND = re.compile(r"^(?:(?:review )?round\s*(\d{1,3})|第([一二三四五六七八九十\d]+)轮(?:审稿|评审)?)\s*:?\s*$", re.I)
_SIMPLE_EDITOR = re.compile(r"^(?:editor(?:['’]s)?(?: comments?)?|编辑(?:意见)?)\s*:", re.I)
_SIMPLE_AUTHOR = re.compile(r"^(?:(?:the )?authors?[’']?s? (?:responses?|replies|reply)|作者回复)\s*:?\s*$", re.I)


_MAIL_DATE = re.compile(r"^\d{1,2}(?:th|st|nd|rd)?\s+[a-z]+\.?,?\s+(?:19|20)\d\d$", re.I)
_PRODUCTION = re.compile(r"\byour paper will be copyedited\b|\bformally accepted,\s+you will receive an email\b", re.I)


def production_letters(src):
    """A salutation by itself is not evidence of a change of speaker."""
    starts = set()
    for i, (pos, line) in enumerate(src.lines):
        if not line.lower().startswith("dear "):
            continue
        cue = _PRODUCTION.search(src.text, pos, pos + 7000)
        if not cue:
            continue
        # Do not claim the intervening referee letter when the cue is in a later letter.
        for j in range(i + 1, len(src.lines)):
            nxt, body = src.lines[j]
            if nxt >= cue.start():
                first = i - 1 if i and _MAIL_DATE.fullmatch(src.lines[i - 1][1]) else i
                starts.add(src.lines[first][0])
                break
            if (_DECISION.match(body) or _AUTHOR.match(body) or _SPEAKER.match(body)
                    or body.lower().startswith("dear ")):
                break
        else:
            starts.add(pos)
    return starts


def sections(src, relocated=()):
    """Give every available character a disposition, including unclear sections."""
    style = _style(src)
    state = ("unassigned", "?", "?")
    events = [(0, state, "unmarked")]
    current = 0
    final_appendix = False
    last_version = -1
    appendix_after = False
    seen = set()
    source_start = 0
    has_license = any(_LEGAL.match(line) for _, line in src.lines)
    production = production_letters(src)
    resume = None

    def move(pos, role, label, person, signal):
        nonlocal state
        nxt = (role, label, person)
        if state == nxt:
            return
        state = nxt
        if events[-1][0] == pos:
            events[-1] = (pos, state, signal)
        else:
            events.append((pos, state, signal))

    for pos, line in _headers(src, relocated):
        if appendix_after:
            move(pos, "author", "?", "?", "after_license")
            final_appendix = True
            appendix_after = False
            resume = None
        version = _VERSION.match(line)
        if final_appendix:
            # Bundled replies can replay every version number, starting with zero.
            # Only a genuinely later version may reopen the review stream.
            if not version or int(version[1]) <= last_version:
                continue
            final_appendix = False
        if style == "versions" and _LEGAL.match(line) and current:
            appendix_after = True
            continue
        if pos in production and state[0] == "reviewer":
            move(pos, "editor", "?", "editor", "production_letter")
            seen.clear()
            resume = None
            source_start = pos
            continue
        report = _REPORT.match(line)
        turn = _ROUND.match(line)
        header = version or report
        tail = line[header.end():].lstrip() if header else line
        sp = _SPEAKER.match(tail)
        if header or turn or _DECISION.match(line) or _AUTHOR.match(line) or _SIMPLE_AUTHOR.match(line):
            resume = None
        elif resume and (sp or _LABEL.match(line) or _LEVEL.match(line) or _LETTER.match(line)
                         or _SIMPLE_EDITOR.match(line) or _DIRECT.match(line)):
            move(pos, *resume, "after_inline_reply")
            resume = None
        if turn:
            current += 1
            move(pos, "reviewer", "round-" + (turn[1] or turn[2]), "?", "round")
            seen.clear()
            source_start = pos
        elif (version and style == "versions") or (report and style != "versions"):
            current += 1
            if version:
                last_version = max(last_version, int(version[1]))
                move(pos, "editor", "V" + version[1], "editor", "version")
            else:
                move(pos, "reviewer", "report-" + report[1].lower(), "?", "round")
            seen.clear()
            source_start = pos
            if sp:
                label = "R" + sp[1].upper()
                move(pos + len(line) - len(tail), "reviewer", state[1], label, "speaker")
                seen.add(label)
        elif _DECISION.match(line):
            if style == "versions":
                move(pos, "editor", state[1], "editor", "decision")
            else:
                current += 1
                move(pos, "editor", "letter-" + str(current), "editor", "decision")
            seen.clear()
            source_start = pos
        elif _SIMPLE_AUTHOR.match(line) or (_AUTHOR.match(line) and
                                            (style != "versions" or "rebuttal" in line.lower())):
            move(pos, "author", state[1], "?", "explicit_reply")
        elif state[0] == "author":
            continue
        elif _INTERLEAVED.match(line):
            resume = state
            move(pos, "author", state[1], "?", "inline_reply")
        elif _SIMPLE_EDITOR.match(line):
            move(pos, "editor", state[1], "editor", "editor_heading")
        elif (_RESPONSE.match(line) and seen and
              (style not in ("versions", "letters") or not has_license or
               line.lower().startswith("response to the reviewers"))):
            move(pos, "author", state[1], "?", "possible_reply")
        elif _LETTER.match(line):
            move(pos, "reviewer", state[1], "?", "reviewer_heading")
        elif sp:
            label = "R" + sp[1].upper()
            suffix = line[sp.end():].strip()
            if suffix.startswith(".") and len(suffix) > 3 and not _LABEL.match(suffix[1:].lstrip()):
                continue
            # A repeated heading with reply language may introduce a quoted copy.
            if (style == "reports" and label == "R1" and label in seen and
                    pos - source_start > 480 and len(seen) > 1 and
                    _REPLY_CUE.search(src.text, pos, min(pos + 16000, len(src.text)))):
                move(pos, "author", state[1], "?", "repeated_heading_check")
                continue
            move(pos, "reviewer", state[1], label, "speaker")
            seen.add(label)
        elif _REVIEW_MARK.match(line) and state[0] in {"editor", "unassigned"}:
            move(pos, "reviewer", state[1], "?", "anonymous")

    spans = []
    turns = set()
    for k, (a, (role, turn, who), signal) in enumerate(events):
        b = events[k + 1][0] if k + 1 < len(events) else len(src.text)
        if b <= a:
            continue
        # Several decisions may precede a pooled appendix of replies.
        if style == "letters":
            if role in {"reviewer", "editor"}:
                turns.add(turn)
            elif role == "author" and signal != "inline_reply":
                if len(turns) > 1:
                    turn, signal = "?", "pooled_reply"
                turns.clear()
        spans.append(dict(role=role, round=turn, speaker=who, begin=a, end=b, signal=signal))
    return style, spans


def _line_boundary(line):
    return bool(_SPEAKER.match(line) or _TITLE.match(line) or _LETTER.match(line)
                or _REVIEW_MARK.match(line) or _LEVEL.match(line) or _META.fullmatch(line)
                or _REPORT.match(line) or _DECISION.match(line) or _VERSION.match(line)
                or _ROUND.match(line) or _SIMPLE_EDITOR.match(line))


def _is_heading(body):
    if _tag(body) == "heading" or _LETTER.fullmatch(body) or _ROUND.fullmatch(body):
        return True
    if _CUE.search(body) or _DUBIOUS.search(body):
        return False
    speaker = _SPEAKER.match(body)
    if speaker:
        suffix = body[speaker.end():].lstrip(": ")
        return not suffix or bool(_ROLE.match(suffix) and len(body) < 105)
    if _SIMPLE_EDITOR.match(body):
        return _SIMPLE_EDITOR.match(body).end() == len(body)
    return bool((_REPORT.match(body) or _VERSION.match(body) or _DECISION.match(body)) and len(body) < 70)


def _split_run(src, span, lines):
    """Keep labels and clauses nested within one speaker's section."""
    a, b = span["begin"], span["end"]
    text = src.text
    boundaries = {a: ("", False)}
    for pos, line in lines:
        marker = _LABEL.match(line)
        if _line_boundary(line):
            boundaries[pos] = ("", True)
            if _SPEAKER.match(line) or _SIMPLE_EDITOR.match(line):
                colon = re.search(r"[:：]\s*(?=\S)", line)
                if colon and not _ROLE.match(line[colon.end():]):
                    marker = _LABEL.match(line[colon.end():])
                    boundaries[pos + colon.end()] = (marker[0].strip() if marker else "", False)
        elif marker:
            boundaries[pos] = (marker[0].strip(), False)
    for match in _INLINE.finditer(text, a, b):
        pos = match.end()
        if pos < b:
            marker = _LABEL.match(text[pos:min(b, pos + 65)])
            if marker:
                boundaries.setdefault(pos, (marker[0].strip(), False))
    # Headers and footers must not swallow adjacent prose.
    for (pos, _), (following, _) in zip(lines, lines[1:]):
        if boundaries.get(pos, ("", False))[1]:
            boundaries.setdefault(following, ("", False))
    current = ""
    group = 0
    cuts = sorted(boundaries) + [b]
    for begin, end in zip(cuts, cuts[1:]):
        label, maybe_head = boundaries[begin]
        begin, end = _strip(text, begin, end)
        if begin == end:
            continue
        body = normalize(text[begin:end])
        if label or not group or _LEVEL.fullmatch(body):
            current = label
            group += 1
        if maybe_head and _is_heading(body):
            yield dict(begin=begin, end=end, group=group, label="", kind="heading", start=False)
            continue
        first = bool(label or not current)
        prev = begin
        for sep in _SPLIT.finditer(text, begin, end):
            if sep.start() < begin + len(label):
                continue
            if sep[0] == "." and (sep.start() - prev < 3 or
                                  _ABBR.search(text[max(prev, sep.start() - 19):sep.start()])):
                continue
            left, right = _strip(text, prev, sep.end())
            if right > left:
                yield _unit(text, left, right, group, current, first)
                first = False
            prev = sep.end()
        left, right = _strip(text, prev, end)
        if right > left:
            yield _unit(text, left, right, group, current, first)


def _unit(text, begin, end, group, label, first):
    body = normalize(text[begin:end])
    content = body[len(label):].lstrip() if first and label else body
    kind = _tag(content)
    if label and first and kind == "context":
        kind = "listed"
    return dict(begin=begin, end=end, group=group, label=label, kind=kind, start=first)


def _fragments(src, sections, *, author):
    """Keep positions correct even when a heading shares a line with the first request."""
    starts = [pos for pos, _ in src.lines]
    for i, seg in enumerate(sections):
        if (seg["role"] == "author") != author:
            continue
        prev = seg["begin"]
        first = bisect_right(starts, prev - 1)
        last = bisect_right(starts, seg["end"] - 1)
        lines = src.lines[first:last]
        if lines and lines[-1][0] + len(lines[-1][1]) > seg["end"]:
            left = lines[-1][0]
            lines[-1] = (left, src.text[left:seg["end"]].rstrip())
        if not lines or lines[0][0] > prev:
            end = lines[0][0] if lines else seg["end"]
            if src.text[prev:end].strip():
                lines.insert(0, (prev, src.text[prev:end].rstrip()))
        for part in _split_run(src, seg, lines):
            if part["begin"] < prev or part["end"] > seg["end"] or src.text[prev:part["begin"]].strip():
                raise ValueError("Gap or duplicate in point index")
            prev = part["end"]
            yield dict(part, section=i)
        if src.text[prev:seg["end"]].strip():
            raise ValueError("Unindexed text in source section")


def publication_notices(text):
    """Only complete publisher notices qualify. Keep the coordinates of every fragment."""
    if "creativecommons.org/" not in text.lower():
        return []
    flat = text.replace("\n", " ").lower()
    results = []
    for a, b in notice_ranges(flat):
        notice = flat[a:b]
        if ("this" in notice[:30] and "creative commons" in notice and "creativecommons.org/" in notice
                and "appropriate credit" in notice and "to view a copy of this" in notice
                and not re.search(r"[?？]|\b(?:reviewer|referee)\s*#?\s*\d+|\bplease\b", notice)):
            results.append((a, b))
    return results


def mark_notices(parts, ranges):
    """Mixed spans stay visible as possible requests and require a source check."""
    j = 0
    for part in parts:
        while j < len(ranges) and ranges[j][1] <= part["begin"]:
            j += 1
        if j < len(ranges) and ranges[j][0] < part["end"]:
            start, stop = ranges[j]
            if start <= part["begin"] and part["end"] <= stop:
                part = dict(part, kind="notice")
            else:
                part = dict(part, notice_overlap=True)
        yield part


def author_fragments(src, index):
    """Keep uncertain reply sections available for an independent reading."""
    return mark_notices(_fragments(src, index["sections"], author=True), index.get("notice_ranges", ()))


def index_sections(src, style, spans):
    """Accept corrected physical section boundaries only if they still account for the whole source."""
    last = 0
    for segment in spans:
        if segment["role"] not in {"editor", "reviewer", "unassigned", "author"}:
            raise ValueError("Unrecognized role")
        if segment["begin"] != last or not last < segment["end"] <= len(src.text):
            raise ValueError("Unaccounted source interval")
        last = segment["end"]
    if last != len(src.text):
        raise ValueError("Unaccounted source tail")
    ranges = publication_notices(src.text)
    points = mark_notices(_fragments(src, spans, author=False), ranges)
    return dict(style=style, sections=spans, units=list(points), notice_ranges=ranges,
                low_text=[i for i, page in enumerate(src.pages, 1) if len(page) < 60],
                status="requires_source_review")


def inventory(blocks, relocated=()):
    """Return the private source separately. Only positions and structural labels enter the index."""
    src = Source.read(blocks)
    return src, index_sections(src, *sections(src, relocated))
