"""Find evidence leads for the full review inventory without filtering the inventory.
完整登记问题后再找作者复述、答复及发表位置。字词重合不代表已答复或得到认可。
"""
from bisect import bisect_right
from collections import defaultdict
import re

from .linkage import proposed_spans
from .pairing import CUES, WORD, normalize, repeated
from .review_points import _LABEL, _SPEAKER, author_fragments, inventory

_RESPONSE = re.compile(
    r"(?:^|\s|[\u2022>])(?:(?:our |authors?[’']?s? )?(?:response|answer|reply)(?: (?:to )?(?:point |comment )?#?\d{1,3})?"
    r"\s*[:.-]|(?:A|R)\s*\d+[.:)]\s+we\b|we (?:believe|respectfully|disagree|now|have|think|show|acknowledge|"
    r"are grateful|were|did|chose|would|will|thank|appreciate|agree|understand|apologize|performed|added|addressed|"
    r"revised|found|do|can|cannot|could|confirm|realize|recognize|consider|tested|clarified|repeated|provide|used)\b|"
    r"thank you\b|as (?:recommended|suggested|requested)\b|in response\b|回复[：:])", re.I)
_ANOTHER = re.compile(
    r"(?:^|\s)(?:reviewer|referee)\s*#?\s*\d+\s*[:(]|"
    r"(?:^|\s)(?:(?:reviewer|referee)\s+)?(?:comment|question|concern|point)\s*#?\s*\d+[.:\s)]", re.I)
_ATTRIBUTION = re.compile(
    r"^(?:['\"“‘>\s]*(?:(?:reviewer|referee|editor|reviewer['’]s|referee['’]s)\s*#?\d*"
    r"\s*(?:comment|concern|question|asks?|requests?|suggests?|remark|point)|"
    r"(?:comment|critique|question|concern|point|suggestion)\s*(?:#?\d+)?\s*[:.)]))", re.I)
_WE = re.compile(r"^(?:\W*\d*\.?\s*)?(?:we\b|our\b|in response\b|thank\b|as (?:suggested|requested)\b)", re.I)
_FOOTER = re.compile(r"(?i)^\s*(?:references?|bibliography|supplementary references)\s*:?\s*$")


def _quotes(src, sections, minimum):
    """Unique local phrase matches. Never join evidence across two different letters."""
    reports = []
    authors = []
    for i, sec in enumerate(sections):
        if sec["role"] == "author" and sec["signal"] not in {"inline_reply", "formatted_reply"}:
            authors.append(i)
        elif sec["role"] in ("reviewer", "editor", "unassigned"):
            reports.append(i)
    if not authors or not reports:
        return []
    # Each search stays within this article. Original locations remain distinct across rounds.
    tokens = {i: list(WORD.finditer(src.text, s["begin"], s["end"])) for i,s in enumerate(sections)}
    output = []
    for j in authors:
        sec = sections[j]
        eligible = [i for i in reports
                    if (i < j or sections[i]["signal"] == "appended_review")
                    and (sec["round"] == "?" or sections[i]["round"] in ("?", sec["round"]))]
        if not eligible:
            continue
        words = []
        origins = []
        for i in eligible:
            words.extend(tokens[i])
            origins.extend([i] * len(tokens[i]))
        other = tokens[j]
        for lo, hi, x, y in repeated(words, other, minimum=minimum):
            if origins[lo] != origins[hi-1]:
                # A concatenation may bridge a speaker change. Recover both sides individually.
                for start in sorted(set(origins[lo:hi])):
                    if len(tokens[start]) < minimum:
                        continue
                    for p,q,r,s in repeated(tokens[start],other[x:y],minimum=minimum):
                        output.append((start,j,tokens[start][p].start(),tokens[start][q-1].end(),
                                       other[x+r].start(),other[x+s-1].end()))
                continue
            output.append((origins[lo],j,words[lo].start(),words[hi-1].end(),other[x].start(),other[y-1].end()))
    return sorted(output,key=lambda row:(row[1],row[4]))


def _trim(text, lo, hi):
    while lo < hi and text[lo].isspace():
        lo += 1
    while hi > lo and text[hi-1].isspace():
        hi -= 1
    return lo,hi


def _answer_limits(src):
    starts = []
    for pos, line in src.lines:
        if _SPEAKER.match(line) or _LABEL.match(line) or _ATTRIBUTION.match(line) or _FOOTER.match(line):
            starts.append(pos)
    return starts


def _answer(src, start, end, stops):
    """Conservative lead only. A later independent point or heading closes the window."""
    m = _RESPONSE.search(src.text,start,end)
    if not m or m.start()-start>260:
        return None
    left = m.start()
    k = bisect_right(stops,start)
    if k<len(stops) and stops[k]<left-2 and not _LABEL.match(src.text[stops[k]:left].strip()):
        return None
    k = bisect_right(stops,m.end())
    if k<len(stops):
        end=min(end,stops[k])
    next_heading=_ANOTHER.search(src.text,m.end(),end)
    if next_heading:
        end=next_heading.start()
    left,end=_trim(src.text,left,end)
    if end<=m.end() or len(WORD.findall(src.text[m.end():end]))<2:
        return None
    return left,end


def _attach(matches, section, begin, end, start_points, units):
    k=max(0,bisect_right(start_points,begin)-1)
    while k<len(units) and units[k]["begin"]<end:
        point=units[k]
        overlap=min(end,point["end"])-max(begin,point["begin"])
        if (point["section"]==section and point["kind"] not in {"heading", "notice"} and
                overlap>=min(36,max(5,(point["end"]-point["begin"])//2))):
            matches.append(k)
        k+=1


def adjacent_replies(src, index):
    """A response label between two requests gives a lead, never a resolution."""
    by_section = defaultdict(list)
    for k, unit in enumerate(index["units"]):
        if unit["kind"] not in {"heading", "notice"}:
            by_section[unit["section"]].append(k)
    for j, section in enumerate(index["sections"]):
        if section["signal"] not in {"inline_reply", "formatted_reply"} or not by_section[j - 1]:
            continue
        units = index["units"]
        previous = by_section[j - 1]
        last = units[previous[-1]]
        if last["label"]:
            group = [n for n in previous if units[n]["group"] == last["group"]]
        else:
            group = previous[-1:]
        a, b = _trim(src.text, section["begin"], section["end"])
        text = src.text[a:b]
        if not text or (section["signal"] == "inline_reply" and not text.partition(":")[2].strip()):
            continue
        flags = ["check_reply_boundary", "check_speaker"]
        if len(group) > 1:
            flags.append("shared_window")
        if section["round"] == "?":
            flags.append("check_round")
        yield dict(status="reply_lead", basis="adjacent", reply_section=j, units=group,
                   question=src.locate(units[group[0]]["begin"], last["end"]),
                   answer=src.locate(a, b), flags=flags, publication_spans=[],
                   actions=[k for k, p in CUES[1].items() if p.search(text)])


def trace(src, index, minimum=8):
    """No source unit is removed. Long replies are checked separately from the reviewer inventory."""
    if type(minimum) is not int or minimum<6:
        raise ValueError("Require at least six words to locate a possible quotation")
    sections=index["sections"]
    units=index["units"]
    positions=[r["begin"] for r in units]
    anchors=_quotes(src,sections,minimum)
    boundaries=_answer_limits(src)
    results = list(adjacent_replies(src, index))
    for i,(sec,reply,a,b,c,d) in enumerate(anchors):
        if b-a<18 or len(re.findall(r"[a-zA-Z]{3,}",src.text[a:b]))<3:
            continue
        matches=[]
        _attach(matches,sec,a,b,positions,units)
        if not matches:
            continue
        # A heading number repeated at the start of the quote belongs to neither question.
        a = max(a, units[matches[0]]["begin"])
        b = min(b, units[matches[-1]]["end"])
        stop=sections[reply]["end"]
        if i+1<len(anchors) and anchors[i+1][1]==reply:
            stop=min(stop,anchors[i+1][4])
        found=dict(question=src.locate(a,b),quote=src.locate(c,d),units=matches,
                   status="quote_only", basis="shared_words", reply_section=reply, actions=[], publication_spans=[])
        results.append(found)
        response=_answer(src,d,stop,boundaries)
        if response:
            left,right=response
            candidate=src.text[left:right]
            # A second quote or a second question needs a human check, not a stronger status.
            flags=[]
            if len(matches)>1:
                flags.append("shared_window")
            if "?" in candidate or "？" in candidate or right-left>4500:
                flags.append("check_reply_boundary")
            if sections[sec]["round"]=="?" or sections[reply]["round"]=="?":
                flags.append("check_round")
            if (sections[reply]["signal"] in ("possible_reply", "repeated_heading_check", "layout_recheck")
                    or sections[sec]["signal"] == "appended_review"):
                flags.append("check_speaker")
            found.update(status="reply_lead",answer=src.locate(left,right),flags=flags,
                         actions=[k for k,p in CUES[1].items() if p.search(candidate)])
    return results


def attributed(src, index, links, parts):
    """Keep possible paraphrases separate from the original questions."""
    by_section = defaultdict(list)
    for link in links:
        if "quote" in link:
            begin, end = link["quote"]
            by_section[link["reply_section"]].append((src.absolute(begin), src.absolute(end)))
    for ranges in by_section.values():
        ranges.sort()
    last_section = None
    output = []
    for part in parts:
        if part["kind"] == "notice":
            continue
        i = part["section"]
        ranges = by_section.get(i, ())
        if i != last_section:
            cursor = 0
            last_section = i
        a, b = part["begin"], part["end"]
        while cursor < len(ranges) and ranges[cursor][1] <= a:
            cursor += 1
        if cursor < len(ranges) and min(b, ranges[cursor][1]) - max(a, ranges[cursor][0]) >= max(1, (b - a) * .65):
            continue
        text = src.text[a:b]
        if _ATTRIBUTION.match(text):
            reason = "attribution"
        elif ("?" in text or "？" in text) and not _WE.match(text):
            reason = "interrogative"
        elif part["kind"] == "request" and part["label"] and not _WE.match(text):
            reason = "numbered_quote_check"
        elif (part["kind"] == "request" and not _WE.match(text)
              and re.search(r"\b(?:the authors?|authors? should|please)\b|请|建议", text, re.I)):
            reason = "possible_quote"
        else:
            continue
        output.append(dict(part, reason=reason))
    return output


def reading_windows(src, index):
    """Point to unlabelled text after a quote. It could still be part of the question."""
    groups = defaultdict(list)
    for k, link in enumerate(index["links"]):
        if "quote" in link:
            groups[link["reply_section"]].append((k, link))
    stops = _answer_limits(src)
    for section, group in groups.items():
        group.sort(key=lambda row: row[1]["quote"][0])
        for j, (k, link) in enumerate(group):
            if link["status"] != "quote_only":
                continue
            left = src.absolute(link["quote"][1])
            right = index["sections"][section]["end"]
            if j + 1 < len(group):
                right = min(right, src.absolute(group[j + 1][1]["quote"][0]))
            stop = bisect_right(stops, left)
            if stop < len(stops):
                right = min(right, stops[stop])
            if right <= left:
                continue
            left, right = _trim(src.text, left, right)
            if not re.search(r"[a-zA-Z]{2,}|[\u4e00-\u9fff]{2,}", src.text[left:right]):
                continue
            yield dict(link=k, window=src.locate(left, right), status="read_in_context")


def build(blocks, published=None, relocated=()):
    """One row per source fragment, regardless of theme, response or publication match."""
    src, idx = inventory(blocks, relocated)
    return link_inventory(src, idx, published)


def link_inventory(src, idx, published=None):
    """A local, manually adjusted section map uses the same evidence checks as the automatic pass."""
    links = trace(src, idx)
    parts = list(author_fragments(src, idx))
    quotes = attributed(src, idx, links, parts)
    idx.update(schema=1, page_starts=src.starts, page_lengths=list(map(len, src.pages)),
               links=links, attributed_pending=quotes, author_units=parts)
    idx["reading_windows"] = list(reading_windows(src, idx))
    for link in links:
        if any(not 0 <= x < len(idx["units"]) for x in link["units"]):
            raise ValueError("Reply candidate lost its source")
    idx["counts"] = {
        "sections": len(idx["sections"]),
        "units": len(idx["units"]),
        "author_fragments": len(parts),
        "reply_units": len({i for link in links if "answer" in link for i in link["units"]}),
        "publication_units": len({i for link in links if link["publication_spans"] for i in link["units"]}),
        "attributed_pending": len(quotes),
        "reading_windows": len(idx["reading_windows"]),
        "low_text_units": len(idx["low_text"]),
    }
    if published:
        attach_publication(src, idx, published)
    return src, idx


def attach_publication(src, idx, published):
    """Add leads without changing the source list, even when there are no matches."""
    leads = [link for link in idx["links"] if "answer" in link]
    if not leads:
        return
    anchors = proposed_spans(src.pages, published, leads)
    if len(anchors) != len(leads):
        raise ValueError("Missing publication trace result")
    marked = set()
    for link, spans in zip(leads, anchors):
        link["publication_spans"] = spans
        if spans:
            marked.update(link["units"])
    idx["counts"]["publication_units"] = len(marked)
