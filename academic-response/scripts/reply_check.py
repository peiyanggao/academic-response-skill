"""Screen literal anchors in a reply and local evidence. / 对照回信与本地依据中的关键文字。

Only positions and findings leave this read-only helper. A match does not establish meaning.
只报告序号、位置和核对提示。词语相同不能证明语义、进度或图面正确。
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys
import unicodedata

MAX_FILE = 4 * 1024 * 1024
MAX_PLAN = 512 * 1024
ROLES = ("present", "added", "removed", "keep")
CHANGE = re.compile(
    r"\b(?:now|added|included|incorporated|revis(?:ed|ion)|updated|changed|modified|"
    r"regenerated|redrawn|corrected|removed|deleted|replaced|moved|expanded|replotted|"
    r"checked|verified|confirmed|reported|renamed|relabel(?:l)?ed|reordered|rewritten|clarified|recalculat(?:ed|ion)|reanaly[sz]ed|reran|repeated|recomputed|implemented|"
    r"we (?:have|show|give|report|describe|provide|specify|state|propose)|"
    r"(?:figure|fig\.?|section|table|appendix|panel) .{0,32}?(?:lists?|shows?|reports?|describes?))\b"
    r"|已(?:将|在|改|加|增|修|删|移|重|补|提|给)|现(?:列|说|给|报|为)", re.I)
CAUTION = re.compile(
    r"\b(?:not|no|never|without|only|except|unless|could|would|should|may|might|will|"
    r"propose\w*|intend\w*|plan\w*|pending|future|aim\w*|if|neither|nor|all|both|every|throughout)\b"
    r"|n['’]t\b|不|未|拟|待核|仅|全部|均已", re.I)
RISK = re.compile(r"~~|\*\*")
DESTINATION = re.compile(r"\b(?:abstract|conclusion[s]?|caption[s]?|legend[s]?|methods?|results?|"
                         r"discussion|introduction|supplement|appendix|(?:fig(?:ure)?|sec(?:tion)?|table|panel)s?\.? \w+)\b"
                         r"|摘要|图注|图例|方法|结果|讨论|结论|附录|正文|补充材料", re.I)
PLURAL = re.compile(r"\b(?:both|throughout|every|all|figures|panels|sections|tables|legends|captions)\b"
                    r"|全部|多处|各处|全文|均已",re.I)
SPEC = importlib.util.spec_from_file_location("revision_marks", Path(__file__).with_name("revision_marks.py"))
marks = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(marks)
CLAIMS = importlib.util.spec_from_file_location("claim_review", Path(__file__).with_name("claim_review.py"))
meaning = importlib.util.module_from_spec(CLAIMS)
CLAIMS.loader.exec_module(meaning)


def require(ok, message="Check the map and ranges / 核对清单和范围"):
    if not ok:
        raise ValueError(message)


def fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Repeated key / 清单字段重复")
        result[key] = value
    return result


def normalized(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def lines_of(text):
    # Count physical lines, including empty ones. Do not follow links or execute source.
    require("\x00" not in text, "Expected plain text / 需纯文本")
    rows = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if rows[-1] == "":
        rows.pop()
    require(0 < len(rows) <= 100000, "Check line count / 核对行数")
    return rows


def excerpt(rows, indices):
    require(type(indices) is list and len(indices) == 2 and
            all(type(i) is int for i in indices) and 1 <= indices[0] <= indices[1] <= len(rows))
    result = "\n".join(rows[indices[0] - 1:indices[1]])
    require(0 < len(result) <= 16384 and result.strip(), "Use a short nonempty passage / 请选择较短的非空段落")
    return result


def evidence(files, where):
    require(type(where) is list and len(where) == 3 and
            type(where[0]) is int and 1 <= where[0] <= len(files))
    return excerpt(files[where[0] - 1], where[1:])


def project(text):
    """Restricted preview only. No proof of actual rendering. / 只做预读。"""
    require(type(text) is str and RISK.search(text))
    return tuple(normalized(x) for x in marks.readings(text))


def occurs(string, term):
    # Preserve sign, precision and comparison. Never match 5 in -5, 0.5 or 5.0.
    left = r"(?<![A-Za-z0-9_])" if term[0].isascii() and (term[0].isalnum() or term[0] == "_") else ""
    right = r"(?![A-Za-z0-9_])" if term[-1].isascii() and (term[-1].isalnum() or term[-1] == "_") else ""
    if term[0].isdigit():
        left += r"(?<![.,+\-−])"
    if term[-1].isdigit():
        right += r"(?![.,]\d)"
    if term[-1] == "%":
        right += r"(?![A-Za-z0-9_%])"
    if term[0] in "=<>":
        left += r"(?<![!<>=])"
    if term.endswith(("<", ">")):
        right += r"(?!=)"
    return bool(re.search(left + re.escape(term) + right, string))


AUXILIARY = re.compile(r"\b(?:we\s+(?:have\s+)?(?:now\s+)?|now\s+)(?=[a-z]+(?:ed|en|wn)\b|reran\b)", re.I)


def multiple_actions(text):
    # Review even already mapped lines. One phrase does not check its neighbours.
    # 一处词面命中不能覆盖同行的其他动作。
    # "We have now added" describes one action. Keep the main verb.
    # 助动词和时间提示与主动作一起计一次。
    return sum(1 for _ in CHANGE.finditer(AUXILIARY.sub("", text))) > 1


def check_item(job, letter, files):
    require(type(job) is dict and {"reply", "after"} <= set(job)
            <= {"reply", "after", "before", "marked", "live", "clause", "layer", "site", "subject", *ROLES})
    marked = job.get("marked", False)
    require(type(marked) is bool and not (marked and "before" in job))
    reply = normalized(excerpt(letter, job["reply"]))
    current = evidence(files, job["after"])
    before = None
    flags = []
    live_excerpt = job.get("live")
    require("live" not in job or marked and live_excerpt is not None)
    if marked:
        before, after = project(current)
        if live_excerpt is not None:
            actual = normalized(evidence(files, live_excerpt))
            require(not RISK.search(actual) and (live_excerpt[0] != job["after"][0] or
                    live_excerpt[1] > job["after"][2] or live_excerpt[2] < job["after"][1]))
            if marks.tidy(actual) != marks.tidy(after):
                flags.append("rendered_text_differs")
            after = actual
    else:
        after = normalized(current)
        if "before" in job:
            require(job["before"] != job["after"], "Choose separate passages / 不能用同一片段作两版")
            before = normalized(evidence(files, job["before"]))
        require(not RISK.search(after) and not RISK.search(before or ""),
                "Choose marked mode or plain live text / 指定修订模式或使用现行纯文本")
    require(any(role in job for role in ROLES[:3]) or "clause" in job, "Map a reply claim / 需核对回信断言")
    if any(role in job for role in ROLES[1:]):
        require(before is not None, "Changes and retained facts need a prior state / 需提供原稿或修订痕迹")
    observations = []
    seen = set()
    for role in ROLES:
        if role not in job:
            continue
        terms = job[role]
        require(type(terms) is list and 1 <= len(terms) <= 32)
        for i, raw in enumerate(terms, 1):
            require(type(raw) is str and raw.isprintable() and 0 < len(raw) <= 240 and raw.strip())
            term = normalized(raw)
            require(term not in seen and not RISK.search(term), "Repeated or marked phrase / 检查重复或含标记的用语")
            seen.add(term)
            issues = []
            if role != "keep" and not occurs(reply, term):
                issues.append("absent_in_reply")
            live = occurs(after, term)
            if role == "removed":
                if live:
                    issues.append("remains_in_current")
            elif not live:
                issues.append("missing_in_current")
            if role in ("keep", "removed") and not occurs(before, term):
                issues.append("missing_in_original")
            if role == "added" and occurs(before, term):
                issues.append("already_in_original")
            observations.append(dict(role=role, index=i, findings=issues))
    if multiple_actions(reply):
        flags.append("check_other_actions")
    if PLURAL.search(reply) or len(DESTINATION.findall(reply)) > 1:
        flags.append("review_each_destination")
    if any(o["findings"] for o in observations):
        flags.append("check_anchor")
    if CAUTION.search(reply) or CAUTION.search(after):
        flags.append("read_scope_status_or_negation")
    if RISK.search(reply):
        flags.append("inspect_reply_markup")
    # Keep term matching backward compatible. Scientific risks have a separate list.
    # 词面检查与科学含义的提示分列，保留旧版字段供既有调用方使用。
    audit = meaning.compare(reply, after)
    claim, source = reply, after
    if "clause" in job:
        claim, source = meaning.pair(job["clause"], reply, after, normalized)
        audit["clause"] = meaning.compare(claim, source)
        audit["read_context"] = (claim != reply or source != after)
    links = meaning.link(claim, source, reply, after, "clause" in job, before is not None,
                         marked and live_excerpt is None, prior=before)
    if not marked and "before" in job and meaning.overlap(job["before"],job["after"]):
        links["mapping"].append("overlapping_versions")
    if "rendered_text_differs" in flags:
        links["cues"].append("rendering_disagrees")
    if "site" in job or "subject" in job:
        require("clause" in job)
        for key in ("site","subject"):
            if key not in job:
                continue
            label=job[key]
            require(type(label) is str and label.isprintable() and 1<=len(label)<=160 and
                    any(ch.isalnum() for ch in label))
            label=normalized(label)
            require(occurs(reply if key=="site" else claim,label))
            if key=="subject" and not occurs(source,label):
                links["cues"].append("subject_not_in_current_clause")
            if key=="site":
                require(reply.count(label)==1)
                if not meaning.literal(after,label):
                    links["mapping"].append("locate_heading_manually")
                target,actual=meaning.sites(label),meaning.sites(after)
                if any(k==t and v!=u for k,v in actual for t,u in target):
                    links["cues"].append("different_number_in_passage")
    if marked and live_excerpt is None:
        audit["cues"].append("preview_only")
    all_cues=set(audit["cues"]) | set(audit.get("clause",{}).get("cues",[]))
    layer = None
    if "layer" in job:
        layer = meaning.trace(job["layer"],job,files,evidence)
        label=job["layer"].get("panel")
        if label:
            expected=meaning.sites(label)
            for s,k in ((reply,"reply"),(after,"current")):
                refs=meaning.sites(s)
                if not expected <= refs or any(t==u and a!=b for t,a in refs for u,b in expected):
                    layer["cues"].append(k+"_check_panel")
        elif len(meaning.sites(reply)|meaning.sites(after))>1:
            layer["cues"].append("identify_target_panel")
        if "mark" in job["layer"] and not meaning.literal(after,job["layer"]["mark"]):
            layer["cues"].append("check_current_mark")
        if layer["cues"] and layer["edit"] in ("assign","remove"):
            layer["hold_meaning_change"]=True
        if "check_definitive_label" in all_cues:
            layer["cues"].append("reconcile_uncertainty")
            if layer["edit"] in ("assign","remove"):
                layer["hold_meaning_change"] = True
    elif {"trace_mark_and_inclusion","check_definitive_label"} & all_cues:
        audit["cues"].append("no_layer_record")
    return dict(reply_lines=job["reply"], evidence_location=job["after"],
                prior_state="inline" if marked else ("excerpt" if before is not None else "unprovided"),
                live_location=live_excerpt, anchors=observations, review_reasons=flags,
                meaning_review=audit, layer_review=layer, claim_link=links)


def check_sites(plan, checked, letter):
    """One location per job. Never merge support across places or across predicates.
    按同一断言逐处核实，禁止把各处信息拼成一处依据。
    """
    groups={}
    for job,r in zip(plan,checked):
        if "clause" not in job:
            continue
        k=(*job["reply"],normalized(job["clause"]["claim"]))
        groups.setdefault(k,[]).append((job,r["claim_link"]))
    for (start,stop,claim),items in groups.items():
        snippet=normalized(excerpt(letter,[start,stop]))
        left,right=meaning.enclosing(snippet,claim)
        sentence=left+claim+right
        labels=[normalized(job.get("site","")) for job,link in items]
        named=meaning.named_places(sentence)
        named_labels=set()
        for name in labels:
            named_labels.update(meaning.named_places(name))
        for i,(job,link) in enumerate(items):
            if not labels[i]:
                if "split_destinations" in link["mapping"]:
                    link["mapping"].append("destination_not_mapped")
                continue
            if not occurs(sentence,labels[i]):
                link["mapping"].append("site_outside_claim_sentence")
            if named-named_labels or ("split_destinations" in link["mapping"] and len(set(labels)-{""})<2):
                link["mapping"].append("check_unmapped_sites")
            if sum(l.casefold()==labels[i].casefold() for l in labels)>1:
                link["mapping"].append("duplicate_site")
            for j,(other,_) in enumerate(items):
                if j==i or not labels[j] or labels[i]==labels[j]:
                    continue
                if any(meaning.overlap(a,b) for a in (job["after"],job.get("live"))
                       for b in (other["after"],other.get("live"))):
                    link["mapping"].append("shared_site_evidence")
                    break


def check(letter, files, plan):
    require(type(plan) is list and 1 <= len(plan) <= 256 and 1 <= len(files) <= 32)
    letter = lines_of(letter)
    files = [lines_of(d) for d in files]
    checked, covered = [], set()
    for i, job in enumerate(plan, 1):
        result = check_item(job, letter, files)
        checked.append(dict(check=i, **result))
        start, stop = result["reply_lines"]
        covered.update(range(start, stop + 1))
    check_sites(plan,checked,letter)
    uncovered = [i for i, line in enumerate(letter, 1) if line.strip() and i not in covered]
    def needs_read(r):
        audit, layer = r["meaning_review"], r["layer_review"]
        return bool(audit["cues"] or audit.get("clause",{}).get("cues") or
                    audit.get("read_context") or layer is not None)
    meaning_checks = [r["check"] for r in checked if needs_read(r)]
    literal_checks = [r["check"] for r in checked if r["review_reasons"]]
    scientific=[r["check"] for r in checked if r["meaning_review"]["priority"]
                or r["meaning_review"].get("clause",{}).get("priority")]
    focused={r["check"] for r in checked if r["claim_link"]["cues"] or r["claim_link"]["mapping"]}
    return dict(scope="selected_excerpts_only", meaning_verified=False, coverage_verified=False,
                manual_review_required=True, checks=checked,
                inspect_scope_first=[r["check"] for r in checked if
                    {"check_object_identifier","check_object_fact_pair","confirm_interval_basis",
                     "agreement_needs_evidence","check_original_position","subject_not_in_current_clause",
                     "check_value_owner","identify_tested_outcome","absence_vs_nondetection",
                     "read_omitted_condition","possible_role_reversal","confirm_value_at_named_site",
                     "resolve_referenced_items","confirm_ranking_unit","verify_original_definition",
                     "recorded_zero_vs_absence","verify_effect_beyond_aim"} & set(r["claim_link"]["cues"])],
                inspect_science_first=scientific,
                inspect_claim_links=[r["check"] for r in checked if r["claim_link"]["cues"]],
                inspect_site_map=[r["check"] for r in checked if r["claim_link"]["mapping"]],
                flagged_checks=literal_checks, inspect_meaning=meaning_checks,
                inspect_any=sorted(set(literal_checks + meaning_checks)|focused),
                check_figure_sources=[r["check"] for r in checked if r["layer_review"] is not None
                                      or "no_layer_record" in r["meaning_review"]["cues"]],
                hold_figure_changes=[r["check"] for r in checked if r["layer_review"] is not None
                                     and r["layer_review"]["hold_meaning_change"]],
                unmapped_nonempty_lines=uncovered,
                possible_multiple_actions=[i for i, s in enumerate(letter, 1) if multiple_actions(s)],
                possible_unmapped_actions=[i for i in uncovered if CHANGE.search(letter[i-1])])


def read_files(paths, minimum=2):
    require(minimum <= len(paths) <= 33)
    result, seen = [], set()
    total = 0
    for path in paths:
        require(not path.is_symlink() and path.is_file()
                and path.suffix.lower() in {".md", ".txt"} and 0 < path.stat().st_size <= MAX_FILE,
                "Use local text or Markdown files up to 4 MiB / 使用不超过 4 MiB 的文本或 Markdown 普通文件")
        info = path.stat()
        key = (info.st_dev, info.st_ino)
        require(key not in seen, "Supply distinct files once / 同一文件只列一次")
        seen.add(key)
        total += info.st_size
        require(total <= 16 * 1024 * 1024, "Use shorter excerpts / 请提供较短节选")
        result.append(path.read_text(encoding="utf-8-sig"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reply", type=Path)
    parser.add_argument("evidence", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        payload = sys.stdin.buffer.read(MAX_PLAN + 1)
        require(len(payload) <= MAX_PLAN, "Map too large / 清单过大")
        plan = json.loads(payload.decode("utf-8-sig"), object_pairs_hook=fields)
        letter, *files = read_files([args.reply, *args.evidence])
        report = check(letter, files, plan)
    except (OSError, ValueError, UnicodeError, RecursionError, OverflowError):
        parser.error("Check UTF-8 .txt/.md files, literal anchors, revision marks and 1-based ranges / 核对文本、修订标记与行号清单")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
