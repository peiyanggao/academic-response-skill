"""Locate wording shared by an apparent reply and a publication. No automatic resolution decisions.
定位答复与发表版之间的共同措辞，不能自动判定问题解决。
"""
import re
from bisect import bisect_right

from .pairing import normalize

WORD = re.compile(r"[A-Za-z0-9]+")
ARTICLE = re.compile(r"\b(Registered Report|Brief Communication|Technical Report|Matters Arising|Resource|"
                     r"Articles?|Letter|Analysis|Review|Perspective|Comment)\s+(?:https?://)?doi\.org/10\.", re.I)
TYPE_NAMES = {s.lower(): s for s in ("Registered Report", "Brief Communication", "Technical Report",
              "Matters Arising", "Resource", "Article", "Letter", "Analysis", "Review", "Perspective", "Comment")}


def header_type(pages, listed):
    # A lower-case "analysis" at the end of a body column may precede the DOI in the text layer.
    printed = set()
    for text in pages[:2]:
        for m in ARTICLE.finditer(text):
            label = m[1]
            if label[:1].isupper() and (m.start() < 200 or
                    re.search(r"\bnature(?:\s+[a-z&]+){0,5}\s*$", text[max(0, m.start() - 72):m.start()], re.I)):
                printed.add("Article" if label.lower() == "articles" else TYPE_NAMES[label.lower()])
    original = "Article" if listed.strip().lower() == "articles" else listed.strip()
    if not printed:
        return "", "no_header"
    label = " | ".join(sorted(printed))
    if len(printed) > 1 or original and original.casefold() != label.casefold():
        return label, "check_type"
    return label, "header_only" if not original else "agrees"


def span(blocks, coords):
    (a, x), (b, y) = coords
    if not (all(type(n) is int for n in (a, b, x, y)) and
            1 <= a <= b <= len(blocks) and 0 <= x <= len(blocks[a - 1]) and
            0 <= y <= len(blocks[b - 1]) and (a != b or x <= y)):
        raise ValueError("Invalid page or offset / 页码或位置无效")
    if a == b:
        return blocks[a - 1][x:y]
    return "\n".join([blocks[a - 1][x:], *blocks[a:b - 1], blocks[b - 1][:y]])


def words(text):
    return [m.group().lower() for m in WORD.finditer(text)]


def citation_context(text, left, right):
    """Advisory flag only. A reference title can be relevant to a citation request."""
    before = text[max(0, left - 175):left]
    after = text[right:right + 170]
    authors = re.search(r"\b\d{1,4}\.\s+[A-Z][\w’'-]+,\s+[A-Z]\.", before)
    source = re.search(r"\b(?:et al\.|References\s+\d+\.)", before)
    year = re.search(r"\b(?:19|20)\d{2}\s*\)\s*\.", after)
    return bool(authors or (year and source))


# Standard rights notices can be embedded mid-sentence on every page of a review.
# Mark their coordinates without changing either text or any word/page offset.
_NOTICE = re.compile(
    r"\b(?:open\s+access\s+)?this (?:peer review )?(?:article|file|work) is licensed "
    r"under a creative commons\b", re.I)
_NOTICE_END = re.compile(
    r"creativecommons\.org/\s*licenses/\s*[a-z-]+/\s*\d+(?:\.\d+)?/?[.]?", re.I)
_RIGHTS_FRAGMENT = re.compile(
    r"\b(?:use,?\s+sharing,?\s+adap-?tation,?\s+distribution and reproduction|"
    r"long as you give appropriate credit|"
    r"if material is not included in the article[’']s creative commons|"
    r"indicated otherwise in a credit line to the material|"
    r"intended use is not permitted by statutory regulation|"
    r"exceeds the permitted use,? you will need to obtain permission|"
    r"directly from the copyright holder|to view a copy of this licen[sc]e)\b", re.I)


def notice_ranges(text):
    """Half-open ranges in normalized text. Partial matches are conservative."""
    ranges = []
    for start in _NOTICE.finditer(text):
        end = _NOTICE_END.search(text, start.end(), start.end() + 1800)
        ranges.append((start.start(), end.end() if end else start.end()))
    ranges.extend(m.span() for m in _RIGHTS_FRAGMENT.finditer(text))
    merged = []
    for lo, hi in sorted(ranges):
        if merged and lo <= merged[-1][1]:
            merged[-1] = merged[-1][0], max(hi, merged[-1][1])
        else:
            merged.append((lo, hi))
    return merged


def _blocked(locations, ranges):
    """Avoid forming new phrases by joining words from opposite sides of a notice."""
    if not ranges:
        return set()
    stops = [hi for _, hi in ranges]
    blocked = set()
    for i, token in enumerate(locations):
        j = bisect_right(stops, token.start())
        if j < len(stops) and token.end() > ranges[j][0]:
            blocked.add(i)
    return blocked


def proposed_spans(blocks, pages, links, minimum=12):
    """Locate unique contiguous word runs, excluding the corresponding question.
    Return physical page, normalized offset and token lengths only. No private text in the table.
    """
    if type(minimum) is not int or minimum < 10:
        raise ValueError("Use at least ten words / 至少十个词")
    blocks = [normalize(t) for t in blocks]
    pages = [normalize(t) for t in pages]
    starts = [0]
    for page in pages:
        starts.append(starts[-1] + len(page) + 1)
    text = "\n".join(pages)
    locations = list(WORD.finditer(text))
    tokens = [m.group().lower() for m in locations]

    def coord(offset):
        i = bisect_right(starts, offset)
        return [i, offset - starts[i - 1]]

    def windows(seq, excluded=()):
        last_blocked = -1
        for j in range(len(seq)):
            if j in excluded:
                last_blocked = j
            i = j - minimum + 1
            if i > last_blocked:
                yield tuple(seq[i:i + minimum]), i

    # Build a small inverted index over answer windows. Count all occurrences in the published text.
    wanted, answers = {}, []
    for link in links:
        question = words(span(blocks, link["question"]))
        answer = span(blocks, link["answer"])
        matches = list(WORD.finditer(answer))
        response = [m.group().lower() for m in matches]
        blocked = _blocked(matches, notice_ranges(answer))
        excluded = {seq for seq, _ in windows(question)}
        positions = [(seq, i) for seq, i in windows(response, blocked) if seq not in excluded]
        for seq, _ in positions:
            wanted[seq] = None
        answers.append(positions)

    for seq, i in windows(tokens, _blocked(locations, notice_ranges(text))):
        if seq in wanted:
            wanted[seq] = i if wanted[seq] is None else -1

    output = []
    for positions in answers:
        runs = []
        for seq, begin in positions:
            offset = wanted[seq]
            if offset is None or offset < 0:
                continue
            if runs and runs[-1][0] + runs[-1][2] - minimum + 1 == begin and runs[-1][1] + runs[-1][2] - minimum + 1 == offset:
                runs[-1][2] += 1
            else:
                runs.append([begin, offset, minimum])
        result = []
        for begin, offset, length in sorted(runs, key=lambda x: (-x[2], x[0])):
            # Suppress low-information numerical lists, headings and links.
            if sum(len(w) > 2 and w.isalpha() for w in tokens[offset:offset + length]) < 7:
                continue
            left = locations[offset].start()
            right = locations[offset + length - 1].end()
            if re.search(r"https?://|creativecommons\.org|doi\.org/|all rights reserved|creative commons|"
                         r"give appropriate credit|in any medium or format|material in this article|"
                         r"link to the .{0,100}licen[sc]e|neutral with regard to jurisdictional claims|"
                         r"supplementary material available at|(?:copyright|licen[sc]e) holder", text[left:right], re.I):
                continue
            flags = ["verify_reference_context"] if citation_context(text, left, right) else []
            result.append(dict(answer_word_offset=begin, publication=[coord(left), coord(right)], words=length,
                               flags=flags))
        output.append(result)
    return output
