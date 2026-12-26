"""Find review/rebuttal candidates within an assigned, screened development set.
在获分配的开发资料中定位问题、复述及答复，不能据此判定已答全。
"""
import argparse
import csv
import os
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from pathlib import Path

from .transfer import allowed_records, read, require, save, table

# The rebuilder operates on screened extracts and never opens a PDF, Word file or reserved excerpt.
# Match contiguous words, not document identifiers. A shared phrase alone is insufficient.
LABELS = ("标题匹配", "有审稿标识")
MARKERS = {
    "version": r"\bVersion\s*[0-9]+\s*:",
    "report": r"Reviewer Reports? on the Initial (?:Version|Submission|Manuscript)|Reports? on (?:the )?(?:Original|Initial) Submission",
    "next_round": r"Reviewer Reports? on the (?:First|Second|Third|Fourth) Revision|(?:Second|Third|First Revision) Decision Letter",
    "letter": r"Reviewers?[’']? Comments\s*:\s*(?:Reviewer|Referee)\s*#?\s*\d",
    "speaker": r"(?:Referee|Reviewer)\s*#?\s*\d+\s*(?:\((?:Remarks?|Comments?|Report)|:\s*(?:\(|Comments?|Remarks?|Report))|Referees?[’']?\s+(?:comments|reports)\s*:",
    "author": r"Author(?:s|s’|’s)?\s+(?:Rebuttals?|Response)(?:\s+to)?\s+(?:the\s+)?(?:Initial|original)(?:\s+reviewer)?(?:\s+(?:comments?|reviews?|reports?|submission))?",
    "start": r"(?:^|(?<=\n))(?:Rebuttal|Author (?:response|rebuttal))\s*#?1\b",
    "license": r"to view a copy of this licen[cs]e|creativecommons.org/licenses/by/4\.0",
    "response": r"(?:^|(?<=\n))(?:(?:Point.by.point\s+)?Responses? to (?:the )?(?:reviewers?|referees?)|Authors?[’']? (?:Rebuttal|Response)(?:\s*[:#]|\s+to\b))",
}
MARKER = re.compile("|".join("(?P<%s>%s)" % item for item in MARKERS.items()), re.I)
WORD = re.compile("[a-zA-Z0-9]+")
REPLY = re.compile(
    r"(?:^|[\s\]\):.])(?:response\b|reply\b|answer\b|we (?:thank|appreciate|agree|disagree|have|are|acknowledge|now|"
    r"apologize|do |added|would|did |believe|understand|find|also|performed|changed|accept|clarified|respectfully|used|were)"
    r"|thank you|our response|authors?[’']? (?:response|reply)|as suggested|in response)", re.I)
NEXT_POINT = re.compile(
    r"\s(?:\d{1,2}[.)]\s+(?=[A-Z“”])|(?:Reviewer|Referee)\s*#?\s*\d+|(?:Comment|Question|Point)\s*#?\s*\d+[:. ]"
    r"|(?:Response|Answer|Reply)\s+(?:to\s+)?(?:Comment|Question|Point)\s+\d+)", re.I)
REQUEST = re.compile(
    r"[?]|\b(?:suggest|should|explain|please|unclear|confus|not clear|missing|would|whether|concern|could|necessary|"
    r"important|appears|need|must |lack|request|more detail|why |difficult|problem|do not|does not|how |clarif|want |"
    r"can |might|recommend|better|provide|not |require|question|uncertain|ambig|convinced|seems|limitation|cannot)", re.I)
PRAISE = re.compile(r"\b(?:no (?:further )?(?:concerns?|comments?|issues?)|no need|fully satisfied|adequately addressed)\b", re.I)
THEMES = {
    "availability": r"\b(?:source code|code availability|data availability|open.source|repositor(?:y|ies)|github|raw data|"
                    r"reproducib\w*|install\w*|dependencies|hard.coded|(?:data|scripts?|software|code).{0,26}(?:available|shared|download)|"
                    r"(?:deposit|share|release|access|download)\w*.{0,30}(?:data|code|files?|scripts?))\b",
    "precision": r"\b(?:sample sizes?|statistical power|underpower\w*|confidence intervals?|error bars?|uncertaint(?:y|ies)|"
                 r"replicate[sd]?|number of independent|standard errors?)\b",
    "multiple": r"\b(?:multiple (?:hypothesis |hypotheses )?(?:testing|comparisons?|hypotheses|tests?|correction)|"
                r"false discovery|bonferroni|benjamini|FDR|p.value correction)\b",
    "selection": r"\b(?:missing (?:data|values|subjects|patients|observations|labels)|exclusion criteria|inclusion criteria|"
                 r"loss to follow.up|selection bias|attrition|missingness|drop.outs?)\b",
    "transfer": r"\b(?:external (?:validat\w*|test\w*|dataset\w*)|independent (?:cohort|test set|sample|validat\w*|dataset)|"
                r"data leakage|overlap between|generalizability|generalisability|out.of.sample|test set|held[- ]out)\b",
    "causal": r"\b(?:causality|causal(?:ly)?|confound(?:ing|ers?)?|reverse caus\w*|association rather than|correlation rather than)\b",
    "sensitivity": r"\b(?:sensitivity (?:analys\w*|test\w*)|robustness|how robust|alternative assumption\w*|"
                   r"different thresholds?|results (?:are|would be) sensitive)\b",
    "scope": r"\b(?:overstat\w*|tone down|toned down|overclaim\w*|over.reach\w*|over.interpret\w*|speculati\w*|"
             r"too strong|not supported|premature|weaken the|temper the)\b",
    "figure": r"\b(?:legends?|figure captions?|colour scale|color scale|scale bars?|axis labels?|axis title|"
              r"symbols? in|along the [xy].axis)\b",
    "reference": r"\b(?:cite|cited|citations?|relevant references?|provide a reference|previous literature|references? should)\b",
    "comparison": r"\b(?:additional control|negative control|positive control|control groups?|baseline model|fair comparison|"
                  r"compared against|benchmarks?|benchmarking|comparison with|ablations?)\b",
    "definition": r"\b(?:how (?:is|are|was|were).{1,40}(?:defined|measured|estimated|calculated|determined)|please define|"
                  r"not defined|definition of|threshold for|cut.off value|measurement error)\b",
}
ACTIONS = {
    "limitation_signal": r"\b(?:cannot|can not|could not|are unable|were unable|beyond the scope|not feasible|not possible|unavailable|not available)\b",
    "disagreement_signal": r"\bwe (?:respectfully )?(?:disagree|do not agree|chose not|decided not|prefer to)\b",
    "narrowing_signal": r"\bwe (?:have )?(?:now )?(?:toned down|tempered|softened|qualified|narrowed|retracted|withdrew)\b",
    "analysis_signal": r"\bwe (?:also |now |have |additionally |therefore |further )*(?:perform|recalculat|conduct|re.?analy|"
                       r"replicated|repeated|tested|computed|analy[sz]|quantified|evaluated|compared|ran |re.ran|carried out|estimated|implemented)",
    "access_signal": r"\bwe (?:have )?(?:now )?(?:made .{0,50}available|deposited|uploaded|released|shared|provided .{0,40}code)",
    "revision_signal": r"\bwe (?:have |now |therefore |also |accordingly |already )*(?:added|clarified|included?|provided|changed|"
                       r"modified|revised|expanded|updated|corrected|edited|addressed|specified|described|rewritten|explained|"
                       r"supplemented|improved|extended|discuss|inserted|amended|rephrased|incorporated|stated|removed|replaced)",
}
CUES = [{key: re.compile(pattern, re.I | re.S) for key, pattern in patterns.items()} for patterns in (THEMES, ACTIONS)]


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).replace("\xad", "").replace("\x02", "-").split())


LATER = re.compile(r"\b(?:decision letter\s*[:,]|version\s*\d+\s*:|reviewer reports? on the "
                   r"(?:first|second|third|fourth) revision\b|open access this peer review file is licensed)", re.I)
RECOVERY = re.compile(
    r"\b(?:author\s+rebu[tf]tals?\s*to\s+ini[tf]ial comments|author rebuttal letter|"
    r"author rebuttal,\s*(?:first revision|initial submission))\s*:"
    r"|(?:\A|(?<=\n))(?:\d{1,3}\s+)?(?:rebuttal letter\b|response to reviewer\s*#?1\b)", re.I)
REPEAT_HEAD = re.compile(
    r"(?:\A|(?<=\n))(?:\d{1,3}\s+)?(?:reviewer comments:\s*|referees[’']? comments:\s*)?"
    r"(?:referee|reviewer)\s*#?\s*1\b(?:\s*\(remarks[^)\n]{0,65}\):?|:| +1\.)", re.I)


def recover_boundaries(text):
    """For ambiguous layouts, require a bounded report, a distinct reply section and actual reply language.
    Text that only describes what a review file usually contains is not a section heading.
    """
    tags = list(MARKER.finditer(text))
    first_round = next((m.start() for m in tags if m.lastgroup == "report"), None)
    for head in RECOVERY.finditer(text):
        before = [m for m in tags if m.start() < head.start() and m.lastgroup in ("speaker", "letter", "report")]
        if not before:
            continue
        if any(m.lastgroup == "next_round" and m.start() < head.start() for m in tags):
            continue
        # Use only the last report after any earlier appeal or response.
        prior = [m.end() for m in tags if m.start() < head.start() and m.lastgroup == "author"]
        start = max(prior, default=0)
        if start and not re.search(r"\bdecision letter\s*[:,]", text[start:head.start()], re.I):
            continue
        before = [m for m in before if m.start() >= start]
        if not before:
            continue
        segments = [m.start() for m in before if m.lastgroup == "letter"]
        left = segments[-1] if segments else before[0].start()
        if head.start() - left < 140 or LATER.search(text, left, head.start()):
            continue
        end = LATER.search(text, head.end())
        stop = end.start() if end else len(text)
        if not REPLY.search(text, head.end(), stop):
            continue
        return "explicit-recovery", left, head.start(), head.end(), stop
    if first_round is None:
        return None
    later = LATER.search(text, first_round)
    stop = later.start() if later else len(text)
    stop = min(stop, next((m.start() for m in tags if m.lastgroup == "next_round" and m.start() > first_round), len(text)))
    first_speaker = next((m for m in tags if m.lastgroup == "speaker" and first_round < m.start() < stop), None)
    if not first_speaker or not re.search(r"\b(?:referee|reviewer)\s*#?\s*1\b",
                                          text[first_speaker.start():first_speaker.end() + 60], re.I):
        return None
    for head in REPEAT_HEAD.finditer(text, first_speaker.end() + 140, stop):
        if REPLY.search(text, head.end(), stop):
            return "repeat-recovery", first_round, head.start(), head.end(), stop
    return None


def boundaries(text):
    tags = [(m.lastgroup, m.start()) for m in MARKER.finditer(text)]
    first = next((i for k, i in tags if k in ("version", "report", "letter", "speaker")), None)
    if first is None or any(k == "author" and i < first for k, i in tags):
        return None
    direct = next((i for k, i in tags if k == "author" and i > first + 140), None)
    if direct is not None:
        end = next((i for k, i in tags if k == "next_round" and i > direct), len(text))
        if any(k == "letter" and i < direct for k, i in tags):
            q_start = next(i for k, i in tags if k == "letter" and i < direct)
            closing = re.search(r"\bDecision Letter\s*(?:\(|:|for|,)", text[direct + 100:], re.I)
            if closing:
                end = min(end, direct + 100 + closing.start())
            return "letter", q_start, direct, direct, end
        return "sequential", first, direct, direct, end
    for k, i in tags:
        if i <= first + 140:
            continue
        if k == "license" and i < len(text) - 140:
            start = text.find("\n", i)
            return k, first, i, start if start >= 0 else i, len(text)
        if k in ("start", "response"):
            end = next((j for label, j in tags if label == "next_round" and j > i), len(text))
            return "rebuttal" if k == "start" else "response-heading", first, i, i, end
    return None


def repeated(question, answer, minimum=12):
    """Consecutive word windows unique in both sections, merged over small layout differences."""
    q = [m.group().lower() for m in question]
    a = [m.group().lower() for m in answer]
    source = {}
    for i in range(len(q) - minimum + 1):
        seq = tuple(q[i:i + minimum])
        source[seq] = i if seq not in source else None
    matches = {}
    for j in range(len(a) - minimum + 1):
        i = source.get(tuple(a[j:j + minimum]))
        if i is not None:
            matches[i] = j if i not in matches else None
    result = []
    for i, j in sorted((i, j) for i, j in matches.items() if j is not None):
        if result:
            _, q_end, _, a_end = result[-1]
            if (i == q_end - minimum + 1 and j == a_end - minimum + 1 or
                    0 <= i - q_end <= 5 and 0 <= j - a_end <= 5 and
                    not REPLY.search(answer[j].string[answer[a_end - 1].end():answer[j].start()])):
                result[-1][1] = i + minimum
                result[-1][3] = j + minimum
                continue
        result.append([i, i + minimum, j, j + minimum])
    return sorted(result, key=lambda x: x[2])


def locate(blocks):
    """Legacy high-specificity leads only. Never use this list as the source inventory."""
    parts = [normalize(p) for p in blocks]
    text = "\n".join(parts)
    starts = [0]
    for p in parts:
        starts.append(starts[-1] + len(p) + 1)
    boundary = boundaries(text) or recover_boundaries(text)
    if not boundary:
        return "undetermined", 0, []
    style, left, right, start, end = boundary
    question, answer = (list(WORD.finditer(text, a, b)) for a, b in ((left, right), (start, end)))
    hits = repeated(question, answer)
    rows = []

    def point(i):
        page = bisect_right(starts, i)
        return [page, i - starts[page - 1]]

    for n, (i, u, j, v) in enumerate(hits):
        if not 15 <= u - i <= 480:
            continue
        begin, finish = question[i].start(), question[u - 1].end()
        quote = text[begin:min(finish + 1, right)]
        themes = [k for k, rx in CUES[0].items() if rx.search(quote)]
        if not themes or not REQUEST.search(quote) or PRAISE.search(quote):
            continue
        after = answer[v - 1].end()
        stop = answer[hits[n + 1][2]].start() if n + 1 < len(hits) else end
        marker = REPLY.search(text, after, min(after + 210, stop))
        if marker is None:
            continue
        lead = marker.start()
        if text[lead].isspace():
            lead += 1
        stop = min(lead + 1100, stop)
        point_break = NEXT_POINT.search(text, marker.end() + 5, stop)
        if point_break:
            stop = point_break.start()
        fragment = text[lead:stop]
        actions = [k for k, rx in CUES[1].items() if rx.search(fragment)]
        if not actions:
            continue
        flags = []
        if style.endswith("-recovery"):
            flags.append("round_and_speaker_check")
        if (len(themes) > 1 or quote.count("?") > 1 or u - i > 95 or
                re.search(r"\b(?:also|additionally|furthermore|in addition|secondly)\b", quote, re.I)):
            flags.append("split_requests")
        if len(actions) > 1:
            flags.append("inspect_actions")
        if point_break:
            flags.append("boundary_check")
        rows.append(dict(question=[point(begin), point(finish)], repeat=point(answer[j].start()),
                         answer=[point(lead), point(stop)], words=u - i, themes=themes, cues=actions,
                         flags=flags, stage="candidate_only"))
    return style, len(hits), rows


def checked_screen(row, path):
    require(path.is_file() and path.resolve() == path, "Missing or redirected screening record")
    item = read(path)
    require(type(item.get("ordinal")) is int and all(row[k] == item.get(k) for k in ("doi", "ordinal", "files", "group")) and
            item["group"] == "development", "Mismatched screen record")
    if item["status"] != "screened":
        require(item["status"] in ("failed", "low_text", "check_paper_identity") and "text" not in item, "Unexpected screening status")
        return item
    require(item["doi_on_first_page"] is True and item["unit"] in ("page", "paragraph") and
            isinstance(item["text"], list) and type(item["units"]) is int and type(item["review_chars"]) is int and
            len(item["text"]) == item["units"] and all(isinstance(t, str) for t in item["text"]) and
            sum(len(t.strip()) for t in item["text"]) == item["review_chars"] >= 500, "Unexpected screening scope")
    return item


def load_screen(row, path):
    item = checked_screen(row, path)
    if item["status"] != "screened":
        return item["status"], 0, []
    return locate(item["text"])


def check_only(folder, rows, owner):
    """Apply later development-only exclusions before reading any screened text."""
    if owner != "skill":
        return set()
    roster = {r["ordinal"]: r["doi"] for r in rows}
    selected = set()
    for rel in ("devtrial/selection.json", "snapshot-check/selection.json", "snapshot-4/check-only/selection.json"):
        path = folder / rel
        require(path.resolve() == path, "Redirected check-only roster")
        if not path.exists():
            continue
        for row in read(path)["rows"]:
            n = row["ordinal"]
            require(type(n) is int and n in roster and roster[n] == row["doi"], "Unknown check-only assignment")
            selected.add(n)
    progress = folder / "delivery" / "分支逐篇进度.csv"
    require(progress.resolve() == progress, "Redirected progress roster")
    if progress.exists():
        seen = set()
        for row in table(progress):
            n = int(row["ordinal"])
            require(n not in seen and n in roster and roster[n] == row["doi"], "Unexpected progress assignment")
            seen.add(n)
            if row["use"] != "not_reserved" or row["layout"] == "locked_warning":
                selected.add(n)
        require(seen == set(roster), "Incomplete progress roster")
    return selected


def save_inventory(output, row, item, index):
    """The full list remains available when no high-specificity pair survives."""
    name = "%04d.json" % row["ordinal"]
    save(output / "review-inventory" / name,
         dict(index, ordinal=row["ordinal"], doi=row["doi"], unit=item["unit"]))
    return dict(indexed_papers=1, **index["counts"])


def run(folder, freeze, owner, output):
    from .review_links import build

    require(folder.resolve() in output.resolve().parents and output.resolve() == output and not output.exists(),
            "Choose a new private output folder within the screened batch")
    plan, frozen = read(folder / "plan.json"), read(freeze)
    rows = allowed_records(plan, frozen, owner)
    excluded = check_only(folder, rows, owner)
    labels = {r["doi"]: r.get("review_label") for r in frozen["records"]}
    output.mkdir(mode=0o700)
    counts = Counter()
    with (output / "coverage.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        fields = ("indexed_papers", "units", "reply_units", "attributed_pending", "low_text_units")
        writer.writerow(["ordinal", "doi", "layout", "shared_spans", "candidates", *fields])
        for pos, row in enumerate(rows, 1):
            name = "%04d.json" % row["ordinal"]
            metrics = {}
            if labels[row["doi"]] not in LABELS:
                style, spans, links = "locked_warning", 0, []
            elif row["ordinal"] in excluded:
                style, spans, links = "check_only", 0, []
            else:
                item = checked_screen(row, folder / "screen" / name)
                if item["status"] == "screened":
                    _, index = build(item["text"])
                    metrics = save_inventory(output, row, item, index)
                    counts.update(metrics)
                    style, spans, links = locate(item["text"])
                else:
                    style, spans, links = item["status"], 0, []
            if links:
                save(output / name, dict(ordinal=row["ordinal"], doi=row["doi"], layout=style, links=links))
            writer.writerow([row["ordinal"], row["doi"], style, spans, len(links),
                             *(metrics.get(field, "") for field in fields)])
            counts[style] += 1
            counts["papers_with_candidates"] += int(bool(links))
            counts["candidates"] += len(links)
            if pos % 200 == 0:
                print(pos, counts["candidates"], flush=True)
    counts["assigned"] = len(rows)
    save(output / "counts.json", dict(counts))
    print(dict(counts))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--owner", choices=("skill", "collection"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.folder.resolve(), args.freeze.resolve(), args.owner, args.output.absolute())
