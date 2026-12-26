"""Check an independent request list against a review sheet. / 核对独立原意见清单与评阅表。"""
import argparse
from copy import deepcopy
import json
import math
import os
import unicodedata
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "pilot-2"
SCHEMA = "requests-2"
RELEASE = "1.0.2"
AXES = (
    ("language", 10, "语言清晰度", "Clarity"),
    ("reasoning", 20, "学术论证", "Reasoning"),
    ("tone", 10, "专业与礼貌", "Tone"),
    ("reviewer", 25, "回应完整性", "Coverage"),
    ("journal", 10, "期刊与编辑要求", "Instructions"),
    ("evidence", 15, "事实与证据一致性", "Evidence"),
    ("trace", 10, "修订可追溯性", "Traceability"),
)
# A source and axis follow from the original record. The evaluator cannot reassign them.
KINDS = {"reviewer": ("reviews", "reviewer"), "reader": ("reviews", "reviewer"),
         "editor": ("editor", "journal"), "policy": ("policy", "journal"),
         "evidence": ("evidence", "evidence"), "trace": ("revision", "trace"),
         "progress": ("revision", "trace")}
STEPS = {"planned": "已计划", "completed": "已完成操作", "revised": "已修改", "finalized": "已定稿",
         "sent_for_approval": "已送批", "approved": "已获批", "included": "已放入提交包",
         "submitted": "已提交", "deposited": "已入库", "public": "已公开", "verified": "已核验"}
PROGRESS_FIELDS = ("claimed_step", "confirmed_steps", "ruled_out_steps", "proof_source")
SOURCE_NAMES = {"reviews": "审稿或读者意见", "editor": "编辑信", "policy": "公开刊规",
                "letter": "回信", "evidence": "结果证据", "revision": "修订稿"}
STATES = {"addressed": "已回应", "justified": "有依据地未采纳", "alternative": "采用获准替代方案",
          "waived": "获明确豁免", "partial": "部分回应", "omitted": "确认漏答", "conflict": "存在冲突",
          "unknown": "待核实", "unassessed": "未核查", "missing": "材料不足", "not_applicable": "不适用",
          "complete": "完整核对", "excerpt": "仅有片段", "quoted": "回信内引述"}
STRENGTH = {"required": "硬性要求", "request": "直接问题", "suggestion": "建议", "check": "核对项"}
NOT_AVAILABLE = {"", "na", "nil", "none", "null", "nan", "tbd", "todo", "unknown", "unavailable", "missing",
                 "notprovided", "notavailable", "notsupplied", "notapplicable", "notchecked", "unverified",
                 "notverified", "pending", "absent", "notseen", "unspecified", "notinspected", "notgiven",
                 "未提供", "没有提供", "未给出", "未见", "未收到", "不详", "待定", "未知", "无", "暂无", "未标注",
                 "未核实", "待核实", "未核查", "未检查", "未确认", "待核对", "未核对", "缺失", "材料不足", "不适用"}


def validate(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def meaningful(value):
    if not isinstance(value, str):
        return False
    token = "".join(c for c in canonical(value) if c.isalnum())
    return token not in NOT_AVAILABLE


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        validate(key not in result, "Duplicate key / 字段重复")
        result[key] = value
    return result


def same_keys(obj, keys, name):
    validate(isinstance(obj, dict) and set(obj) == set(keys), name + " — check fields / 请核对字段")


def require_text(obj, keys, name):
    for k in keys:
        validate(meaningful(obj[k]), name + "." + k + " — give the actual basis / 需要有效内容")


def sources_template(keys):
    result = {}
    for k in keys:
        row = {"state": "missing", "location": ""}
        if k in ("editor", "policy"):
            row.update(applies_to="", checked_on="")
        result[k] = row
    return result


def template():
    return {"schema": SCHEMA, "rechecked": False, "sources": sources_template(SOURCE_NAMES),
            "items": [{"id": "", "kind": "reviewer", "round": "", "speaker": "", "number": "", "part": "",
                       "location": "", "request": "", "strength": "request", "alternative": ""}]}


def check_day(value, mark, latest):
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(mark + " — expected YYYY-MM-DD / 日期须为年-月-日") from None
    validate(day.isoformat() == value, mark + " — use YYYY-MM-DD / 日期须为年-月-日")
    validate(day <= latest, mark + " — after review date / 日期晚于核查基准日")
    return day


def validate_sources(sources, keys, as_of=None):
    model = sources_template(keys)
    same_keys(sources, keys, "sources")
    for k, source in sources.items():
        same_keys(source, model[k], k)
        validate(all(isinstance(v, str) for v in source.values()), k + " — expected text / 需要文本")
        state = source["state"]
        allowed = {"complete", "excerpt"}
        if k != "letter":
            allowed.update(("missing", "not_applicable"))
        if k in ("reviews", "editor"):
            allowed.add("quoted")
        validate(state in allowed, k + " — invalid material state / 材料状态无效")
        details = set(source) - {"state"}
        if state in ("missing", "not_applicable"):
            validate(all(not source[x].strip() for x in details), k + " — omit unavailable locators / 缺材料时位置留空")
            continue
        require_text(source, details, k)
        if k in ("editor", "policy"):
            check_day(source["checked_on"], k + ".checked_on", as_of or date.today())
        if k == "policy":
            url = urlsplit(source["location"])
            validate(url.scheme == "https" and url.hostname and not url.username and not url.password
                     and not any(c.isspace() for c in source["location"]),
                     "policy — cite the official HTTPS URL / 公开刊规须列官方链接")


def progress_status(row, sources, mark):
    """Compare the same object and version. A different step never implies this one."""
    validate(row["claimed_step"] in STEPS and row["proof_source"] in ("revision", "evidence", "editor"),
             mark + " — check claimed step and source / 请核对所称进度及出处")
    for key in ("confirmed_steps", "ruled_out_steps"):
        values = row[key]
        validate(type(values) is list and all(isinstance(s, str) and s in STEPS for s in values)
                 and len(set(values)) == len(values), mark + "." + key + " — list distinct steps / 请逐项列出进度且不可重复")
    yes, no = row["confirmed_steps"], row["ruled_out_steps"]
    validate(not set(yes).intersection(no), mark + " — reconcile sources / 先解决同一进度的来源冲突")
    validate(not (yes or no) or sources[row["proof_source"]]["state"] in ("complete", "excerpt"),
             mark + " — cite direct support / 须提供独立于回信的依据")
    step = row["claimed_step"]
    return "addressed" if step in yes else "conflict" if step in no else "unknown"


def inventory(requests):
    fields = set(template())
    today = date.today()
    if isinstance(requests, dict) and "as_of" in requests:
        fields.add("as_of")
        today = check_day(requests["as_of"], "as_of", today)
    same_keys(requests, fields, "requests")
    validate(requests["schema"] == SCHEMA and type(requests["rechecked"]) is bool
             and isinstance(requests["items"], list), "Expected requests-2 / 请使用新版原意见模板")
    validate_sources(requests["sources"], SOURCE_NAMES, today)
    ids, origins = set(), set()
    for n, row in enumerate(requests["items"], 1):
        mark = "Item / 原项 " + str(n)
        validate(isinstance(row, dict), mark + " — expected object / 需要子项记录")
        progress = row.get("kind") == "progress"
        keys = list(template()["items"][0])
        if progress:
            keys.extend(PROGRESS_FIELDS)
        flags = []
        if row.get("kind") in ("reviewer", "reader", "editor", "policy"):
            if "request_complete" in row:
                flags.append("request_complete")
            if "substantive" in row and row["kind"] != "policy":
                flags.append("substantive")
        same_keys(row, keys + flags, mark)
        validate(all(type(row[k]) is bool for k in flags), mark + " — boolean flags required / 标记须为布尔值")
        require_text(row, set(keys) - {"alternative", "confirmed_steps", "ruled_out_steps"}, mark)
        if progress:
            progress_status(row, requests["sources"], mark)
        validate(isinstance(row["alternative"], str) and (not row["alternative"] or meaningful(row["alternative"])),
                 mark + " — alternative / 获准替代方案")
        uid, kind, strength = row["id"], row["kind"], row["strength"]
        validate(uid == uid.strip() and canonical(uid) not in ids, mark + " — duplicate or invalid ID / 编号重复或无效")
        ids.add(canonical(uid))
        origin = tuple(canonical(row[x]) for x in ("kind", "round", "speaker", "number", "part"))
        validate(origin not in origins, mark + " — duplicate original part / 重复原子项")
        origins.add(origin)
        validate(kind in KINDS and strength in STRENGTH and
                 (strength == "check") == (kind in ("evidence", "trace", "progress")), mark + " — kind or strength / 类型或强度异常")
        if strength == "check":
            validate(not row["alternative"], mark + " — evidence checks cannot be replaced / 证据核查不设替代项")
        if kind in ("editor", "policy", "reader", "reviewer"):
            source = requests["sources"][KINDS[kind][0]]
            validate(source["state"] not in ("missing", "not_applicable"), mark + " — original unavailable / 缺原意见依据")
    # A private snapshot preserves the actual questions, strengths and source scope.
    # Order and JSON formatting do not affect these field-level comparisons.
    snapshot = deepcopy(requests)
    snapshot["items"] = {row["id"]: row for row in snapshot["items"]}
    return snapshot


def changed_field(original, saved, path=""):
    """Compare every typed field. Return a field path without echoing private values or IDs."""
    if type(original) is not type(saved):
        return path or "original_items"
    if isinstance(original, dict):
        if original.keys() != saved.keys():
            return path or "original_items"
        for n, (key, value) in enumerate(original.items(), 1):
            name = f"items[{n}]" if path == "items" else (path + "." + key if path else key)
            changed = changed_field(value, saved[key], name)
            if changed:
                return changed
        return ""
    if isinstance(original, list):
        if len(original) != len(saved):
            return path
        for i, (a, b) in enumerate(zip(original, saved)):
            changed = changed_field(a, b, f"{path}[{i}]")
            if changed:
                return changed
        return ""
    return "" if original == saved else path


def prepare(requests):
    return {"rubric": VERSION, "original_items": inventory(requests),
            "checks": [{"id": row["id"], "status": "unassessed", "reply": "", "reported": "", "basis": "", "action": ""}
                       for row in requests["items"]],
            "axes": {k: {"score": None, "status": "missing", "basis": "", "action": ""} for k, *_ in AXES}}


def compare(requests, sheet):
    """Check every expected ID, including ones absent from the review sheet."""
    same_keys(sheet, ("rubric", "original_items", "checks", "axes"), "assessment")
    original = inventory(requests)
    changed = changed_field(original, sheet["original_items"])
    validate(sheet["rubric"] == VERSION and not changed,
             "Original list changed. Prepare a new sheet / 原意见或材料范围有变，请重新生成核查表 " + (changed or "rubric"))
    sources = requests["sources"]
    validate(isinstance(sheet["checks"], list), "Expected checks / 需要逐项记录")
    expected = {r["id"]: r for r in requests["items"]}
    seen = {}
    for i, c in enumerate(sheet["checks"], 1):
        mark = "Check / 核查项 " + str(i)
        same_keys(c, ("id", "status", "reply", "reported", "basis", "action"), mark)
        validate(all(isinstance(x, str) for x in c.values()), mark + " — expected text / 需要文本")
        uid = c["id"]
        validate(uid in expected and uid not in seen, mark + " — extra or duplicate ID / 编号不匹配或重复")
        seen[uid] = c
    rows = []
    for uid, item in expected.items():
        c = seen.get(uid, {"id": uid, "status": "unassessed", "reply": "", "reported": "", "basis": "", "action": ""})
        status = c["status"]
        source, axis = KINDS[item["kind"]]
        binding = item["strength"] == "required"
        validate(status in ("addressed", "justified", "alternative", "waived", "partial", "omitted", "conflict",
                            "unknown", "unassessed"), uid + " — invalid status / 核查状态错误")
        if status == "unassessed":
            validate(not any(c[k].strip() for k in ("reply", "reported", "basis", "action")),
                     uid + " — finish this check / 请填写核查状态")
        else:
            require_text(c, ("basis", "action"), uid)
            if item["kind"] == "progress":
                source = item["proof_source"]
                require_text(c, ("reply", "reported"), uid)
                required = progress_status(item, sources, "progress")
                validate(status == required, "Progress claim / 进度措辞须按已核记录判断 " + required)
            if status not in ("omitted", "unknown", "waived"):
                require_text(c, ("reply",), uid)
                # A quoted zero answer is meaningful only alongside the locator, basis and action.
                # 允许据实引用零例回答，仍须有位置、核查依据及行动。
                if canonical(c["reported"]) not in ("无", "无。", "none", "none."):
                    require_text(c, ("reported",), uid)
            validate(status != "justified" or not binding and axis in ("reviewer", "journal"),
                     uid + " — a mandatory instruction needs compliance or a waiver / 硬性要求须满足或获豁免")
            validate(status != "alternative" or meaningful(item["alternative"]), uid + " — no authorized alternative / 无替代依据")
            validate(status != "waived" or binding and sources["editor"]["state"] in ("complete", "excerpt")
                     and meaningful(c["reply"]), uid + " — cite the explicit waiver / 必须定位明确豁免")
            if source in ("evidence", "revision"):
                validate(status == "unknown" or sources[source]["state"] not in ("missing", "not_applicable"),
                         uid + " — no evidence inspected / 尚未核对证据，请使用 unknown")
            if status == "omitted":
                complete = item.get("request_complete", sources[source]["state"] == "complete")
                validate(sources["letter"]["state"] == "complete" and complete,
                         uid + " — excerpts require a complete request and full reply. Otherwise use unknown"
                         " / 须见完整子项及整封回信，否则用 unknown")
        rows.append({**item, **c, "axis": axis, "binding": binding})
    return rows, sources


def assess(requests, sheet, coverage_only=False):
    rows, sources = compare(requests, sheet)
    groups = {k: [r for r in rows if r["axis"] == k] for k, *_ in AXES}
    groups["reasoning"] = [r for r in rows if r.get("substantive", r["axis"] == "reviewer")]
    by_kind = {KINDS[r["kind"]][0] for r in rows}
    uncovered_sources = [k for k in ("reviews", "editor", "policy") if k not in by_kind and
                         sources[k]["state"] in ("complete", "quoted", "excerpt")]
    unknown = [r["id"] for r in rows if r["status"] == "unknown"]
    unchecked = [r["id"] for r in rows if r["status"] == "unassessed"]
    omissions = [r["id"] for r in rows if r["status"] == "omitted"]
    conflicts = [r["id"] for r in rows if r["status"] == "conflict"]
    unmet = [r["id"] for r in rows if r["binding"] and r["status"] in ("partial", "omitted", "conflict")]
    unanswered = [r["id"] for r in rows if r["strength"] == "request" and r["status"] in ("partial", "omitted")]
    gaps = [r["id"] for r in rows if r["status"] in ("partial", "omitted")]
    priority = list(dict.fromkeys(conflicts + unmet + unanswered + unchecked + unknown + gaps))
    limitations = []
    if not requests["rechecked"]:
        limitations.append("recheck")
    if uncovered_sources:
        limitations.append("no_items")
    if any(source["state"] in ("quoted", "excerpt") for source in sources.values()) or any(
            r.get("request_complete") is False for r in rows):
        limitations.append("limited_scope")
    missing_sources = [k for k in SOURCE_NAMES if sources[k]["state"] == "missing"]
    if missing_sources:
        limitations.append("missing_sources")
    # An action log may support a progress verb despite no inspection of the actual revision.
    progress_only = bool(groups["trace"]) and not any(r["kind"] == "trace" for r in groups["trace"])
    if progress_only:
        limitations.append("no_revision_check")
    if conflicts or unmet or unanswered or unchecked or unknown or any(
            r["strength"] == "check" and r["status"] in ("omitted", "partial") for r in rows):
        limitations.append("open_checks")
    totals = {}
    for key, group in (("requests", groups["reviewer"] + groups["journal"]),
                       ("verification", groups["evidence"] + groups["trace"])):
        totals[key] = {"expected": len(group), "checked": sum(c["status"] != "unassessed" for c in group),
                       "resolved": sum(c["status"] in ("addressed", "justified", "alternative", "waived") for c in group)}
    result = {"release": RELEASE, "rubric": VERSION, "total": None, "rated": 0, "scores": {}, "missing": [], "not_applicable": [],
              "reasoning_items": [r["id"] for r in groups["reasoning"]],
              "coverage": totals, "priority": priority, "conflicts": conflicts, "unmet_required": unmet,
              "unassessed": unchecked, "unknown": unknown, "omitted": omissions, "unanswered": unanswered,
              "uncovered_sources": uncovered_sources, "missing_sources": missing_sources,
              "limitations": limitations, "suppressed_axes": []}
    result["verification_by_kind"] = {
        kind: {r["id"]: r["status"] for r in rows if r["kind"] == kind}
        for kind in ("evidence", "trace", "progress")}
    if coverage_only:
        return result
    axes = sheet["axes"]
    same_keys(axes, (k for k, *_ in AXES), "axes")
    points = 0
    for k, weight, *_ in AXES:
        entry = axes[k]
        same_keys(entry, ("status", "score", "basis", "action"), k)
        require_text(entry, ("basis", "action"), k)
        value, status = entry["score"], entry["status"]
        validate(isinstance(status, str), k + " — invalid status / 评级状态无效")
        group = groups[k]
        states = {r["status"] for r in group}
        if status in ("missing", "not_applicable"):
            validate(value is None, k + " — unassessed scores must be null / 未评必须留空")
            validate(status != "not_applicable" or not group and k not in ("language", "tone"),
                     k + " — existing check cannot be dismissed / 不可忽略已有核查项")
            result[status].append(k)
        else:
            validate(status == "rated" and type(value) is int and 0 <= value <= 4, k + " — expected 0–4 / 须为整数")
            if k == "reasoning" and not group:
                raise ValueError("reasoning — mark scholarly editor requests substantive or leave this axis unrated"
                                 " / 编辑的学术要求请标 substantive，无实质问题时此维不评分")
            validate(k in ("language", "tone") or group, k + " — missing corresponding items / 缺对应核查项")
            # Never pass through an unsupported rating even when the submitted sheet gives full credit.
            if (k == "trace" and progress_only or states & {"unassessed", "unknown"} or
                    any(r.get("request_complete") is False for r in group) or
                    k == "reasoning" and states <= {"omitted", "waived"} or
                    value == 4 and states & {"conflict", "partial", "omitted"}):
                result["suppressed_axes"].append(k)
                result["missing"].append(k)
                value = None
            else:
                points += weight * value
                result["rated"] += 1
        result["scores"][k] = value
    if result["rated"] == len(AXES) and not limitations:
        result["total"] = (points + 2) // 4
    return result


def report(requests, sheet, lang="zh", coverage_only=False):
    """Show the checks and consequences first. The plot never receives user excerpts."""
    result = assess(requests, sheet, coverage_only)
    rows, sources = compare(requests, sheet)
    zh = lang == "zh"

    def tr(cn, en):
        return cn if zh else en

    def quote(text):
        # Untrusted manuscript text stays on one line, including inside Markdown tables.
        return "".join("&#" + str(ord(c)) + ";" if c in "\\|\x60*_[]<>&#!~$" else c
                       for c in " ".join(text.split())) or "—"

    def state(name):
        return tr(STATES[name], name.replace("_", " "))

    def origin(key):
        return tr(SOURCE_NAMES[key], key)

    by_id = {r["id"]: r for r in rows}
    labels = {k: tr(zh_label, en_label) for k, _, zh_label, en_label in AXES}
    lines = ["# " + tr("回信逐条核查", "Response letter review"), "",
             "## " + tr("优先处理", "Priorities"), ""]
    if result["conflicts"]:
        lines.extend(["**" + tr("先核对冲突的事实与版本。", "Resolve conflicting facts and versions first.") + "**", ""])
    if result["unmet_required"]:
        lines.extend(["**" + tr("仍有必改项。", "Mandatory requirements remain open.") + "**", ""])
    for i, uid in enumerate(result["priority"], 1):
        c = by_id[uid]
        if c["status"] == "unassessed":
            reason = quote(c["request"])
            action = tr("回到原意见和回信逐项比对。", "Compare the original point with the reply.")
        else:
            reason, action = quote(c["basis"]), quote(c["action"])
        lines.append(f'{i}. **{quote(uid)}** · {state(c["status"])} · {reason} → {action}')
    if not result["priority"]:
        lines.append(tr("已核查的范围内未标出冲突或漏答。", "No conflict or omission flagged within the checked scope.")
                     if rows else tr("未列出可比对的子项，无法判断有无漏答。", "No listed items. Coverage is unknown."))
    lines.append("")
    if "recheck" in result["limitations"]:
        lines.extend([tr("先将清单与原信逐段复读，确认没有拆漏。", "Recheck the list against the original documents."), ""])
    if "no_items" in result["limitations"]:
        lines.extend([tr("以下材料尚未列出可核查项目。", "No items listed for these sources.") +
                      " " + " · ".join(map(origin, result["uncovered_sources"])), ""])
    if result["missing_sources"]:
        lines.extend([tr("尚缺核查材料。", "Sources still needed.") +
                      " " + " · ".join(map(origin, result["missing_sources"])), ""])
    if "limited_scope" in result["limitations"]:
        lines.extend([tr("仅评所给片段、引述或子项中可核对的部分。材料覆盖有限，暂不合成总分。",
                         "Excerpts, quotations or incomplete requests limit the checks. Overall score withheld."), ""])
    if "no_revision_check" in result["limitations"]:
        lines.extend([tr("只登记了进度，尚未单列修订位置核查。可追溯性暂不评分。",
                         "Progress was recorded without a separate revision check. Traceability is unscored."), ""])
    if rows and not result["verification_by_kind"]["progress"]:
        lines.extend([tr("清单未单列进度断言。若回信声称已定稿、获批或提交等，请逐项核对。",
                         "No progress claims were listed separately. Check any claims of finalization, approval or submission."), ""])
    if result["verification_by_kind"]["progress"]:
        for kind, cn_label, en_label in (("evidence", "事实依据", "Factual support"),
                                        ("trace", "修订位置", "Revision location"),
                                        ("progress", "进度措辞", "Progress wording")):
            statuses = list(result["verification_by_kind"][kind].values())
            count = len(statuses)
            supported = statuses.count("addressed")
            lines.append("- **" + tr(cn_label, en_label) + "**　" +
                         (tr(f"有直接支持 {supported}/{count} 项", f"Direct support for {supported}/{count}")
                          if count else tr("未单列", "No separate items")))
        lines.append("")
    for k, label in (("requests", tr("意见与要求", "Requests")), ("verification", tr("事实与修订", "Verification"))):
        count = result["coverage"][k]
        if count["expected"]:
            lines.append(f'- **{label}**　' + tr(f'已核查 {count["checked"]}/{count["expected"]} 项，'
                                               f'其中 {count["resolved"]} 项有充分答复或支持。',
                                               f'{count["checked"]}/{count["expected"]} checked, '
                                               f'{count["resolved"]} adequately addressed or supported.'))
    if rows:
        lines.extend(["", "## " + tr("原意见与回信对照", "Original items and replies"), "",
                      tr("| 编号 | 轮次、发言人、原编号及位置 | 要求或核查点 | 回信位置与作者所述 | 判断 | 核查所见 | 下一步 |",
                         "| ID | Round, speaker, point and source | Request or check | Reply location and claim | Status | Observed | Next step |"),
                      "|---|---|---|---|---|---|---|"])
        for r in rows:
            locator = " · ".join(r[f] for f in ("round", "speaker", "number", "part", "location"))
            requirement = tr(STRENGTH[r["strength"]], r["strength"]) + " · " + r["request"]
            if r.get("substantive", r["axis"] == "reviewer"):
                requirement += tr(" · 学术论证", " · Reasoning")
            if "request_complete" in r:
                requirement += (tr(" · 子项完整", " · Complete point") if r["request_complete"] else
                                tr(" · 子项不完整", " · Incomplete point"))
            if r["kind"] == "progress":
                def describe(steps):
                    return ", ".join(tr(STEPS[s], s.replace("_", " ")) for s in steps) or "—"
                requirement += (" · " + tr("声称", "Claimed") + " " + describe([r["claimed_step"]])
                                + " · " + tr("确认", "Confirmed") + " " + describe(r["confirmed_steps"])
                                + " · " + tr("明确否定", "Explicitly ruled out") + " " + describe(r["ruled_out_steps"])
                                + " · " + origin(r["proof_source"]))
            elif r["kind"] == "evidence":
                requirement += tr(" · 事实核对", " · Fact check")
            if r["alternative"]:
                requirement += tr("。允许的替代方案为", ". Allowed alternative is ") + r["alternative"]
            lines.append("| " + " | ".join(quote(v) for v in (r["id"], locator, requirement,
                         " · ".join(filter(None, [r["reply"], r["reported"]])), state(r["status"]), r["basis"], r["action"])) + " |")
    if not coverage_only:
        total = (str(result["total"]) + "/100" if result["total"] is not None
                 else tr("暂不合成总分", "Overall score withheld"))
        lines.extend(["", "## " + total + " · " + str(result["rated"]) + tr("/7 维可评", "/7 axes rated"), "",
                      tr("| 维度 | 权重 | 得分 | 依据 | 建议 |", "| Axis | Weight | Score | Basis | Next step |"),
                      "|---|---:|---:|---|---|"])
        for k, w, *_ in AXES:
            entry = sheet["axes"][k]
            score = result["scores"][k]
            if k in result["suppressed_axes"]:
                note = [tr("暂缓", "Withheld"), tr("与核查记录不符或尚未核全。", "Incomplete or inconsistent checks."),
                        tr("先核对以上子项再评级。", "Review the items above and reassess.")]
            else:
                note = [str(score) + "/4" if score is not None else state(entry["status"]),
                        quote(entry["basis"]), quote(entry["action"])]
            lines.append(f'| {labels[k]} | {w}% | ' + " | ".join(note) + " |")
        lines.extend(["", tr("按试用权重汇总。材料不足和不适用均不计零分。分数不能预测接收结果。",
                             "Pilot weights. Missing or inapplicable axes do not count as zero. No acceptance prediction.")])
    lines.extend(["", "## " + tr("材料范围", "Scope"), ""])
    if "as_of" in requests:
        lines.append("- " + tr("核查基准日", "Review date") + " · " + requests["as_of"])
    for key, entry in sources.items():
        refs = [origin(key), state(entry["state"])] + [quote(entry[x]) for x in ("location", "applies_to", "checked_on")
                                                      if entry.get(x)]
        lines.append("- " + " · ".join(refs))
    lines.extend(["", tr("仅核对已列出的子项及所填依据。原信拆分与证据真实性仍需评阅者确认。",
                         "This checks listed items and recorded findings. Verify extraction and source accuracy separately.")])
    return "\n".join(lines) + "\n"


def radar(requests, sheet, lang="zh"):
    """A portable, self-contained image. No external objects, user text, or raw letter."""
    result = assess(requests, sheet)
    zh = lang == "zh"
    def tr(cn, en):
        return cn if zh else en
    def point(i, r):
        angle = i * 2 * math.pi / len(AXES)
        return (396 + r * math.sin(angle), 391 - r * math.cos(angle))
    def poly(radii):
        return " ".join("%.2f,%.2f" % point(i, r) for i, r in enumerate(radii))
    ink, muted, line, teal, rust = "#152C39", "#455F6B", "#BACDD2", "#076E6A", "#A04421"
    title = tr("回信质量评阅", "Response letter review")
    values = list(result["scores"].values())
    labels = [tr(cn, en) for _, _, cn, en in AXES]
    brief = [str(v) + "/4" if v is not None else
             tr("不适用", "N/A") if k in result["not_applicable"] else
             tr("暂缓", "Withheld") if k in result["suppressed_axes"] else tr("材料不足", "Missing")
             for (k, *_), v in zip(AXES, values)]
    total = str(result["total"]) + " / 100" if result["total"] is not None else tr("暂不计总分", "No overall score")
    desc = " · ".join([total] + [l + " " + t for l, t in zip(labels, brief)])
    warning = len(result["priority"])
    status = (tr("先核对冲突事实", "Resolve conflicts first") if result["conflicts"] else
              tr("仍有必改项", "Required changes open") if result["unmet_required"] else
              tr("存在未核查子项", "Review unchecked items") if result["unassessed"] else
              tr(f"{warning} 项需先处理", f"{warning} priority check" + ("s" if warning > 1 else "")) if warning else
              tr("请核对材料范围", "Check source coverage") if result["total"] is None else
              tr("请结合逐条依据阅读", "Read with the evidence"))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" '
             'width="792" height="728" viewBox="0 0 792 728" '
             'font-family="Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
             '<title id="title">' + title + '</title><desc id="desc">' + escape(status + " · " + desc) + '</desc>',
             '<rect width="792" height="728" fill="#FCFDFC"/>']
    def text(x, y, value, size, color=ink, weight=400, anchor="middle"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{color}">{escape(value)}</text>')
    text(40, 39, "ACADEMIC RESPONSE v" + RELEASE + tr("    /    试评 02", "    /    PILOT 02"), 15, teal, 600, "start")
    text(40, 83, title, 34, ink, 600, "start")
    text(751, 51, total, 34 if result["total"] is not None else 24, ink, 600, "end")
    text(751, 82, status, 18, rust if warning else muted, 500, "end")
    parts.append(f'<path d="M40 109 H752 M40 665 H752" stroke="{line}" fill="none"/>')
    for level in (4, 3, 2, 1):
        parts.append(f'<polygon points="{poly([45 * level] * 7)}" fill="none" stroke="{line}" stroke-width="1.25"/>')
    for i, v in enumerate(values):
        x, y = point(i, 180)
        dash = ' stroke-dasharray="4 5"' if v is None else ""
        parts.append(f'<line x1="396" y1="391" x2="{x:.1f}" y2="{y:.1f}" stroke="{line}"{dash}/>')
    if None not in values:
        parts.append(f'<polygon points="{poly([v * 45 for v in values])}" fill="{teal}" fill-opacity=".13" '
                     f'stroke="{teal}" stroke-width="3.5" stroke-linejoin="round"/>')
    # Fixed label positions leave room for the longest bilingual label.
    places = [(396, 153), (624, 245), (672, 428), (509, 602), (283, 602), (120, 428), (168, 245)]
    for i, (pos, label, v, note) in enumerate(zip(places, labels, values, brief)):
        color = muted if v is None else rust if v < 2 else teal
        if v is not None:
            x, y = point(i, v * 45)
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}"/>')
        text(pos[0], pos[1], label, 20, ink, 500)
        text(pos[0], pos[1]+28, note, 21, color, 600)
    text(40, 702, tr(f"可评 {result['rated']}/7 维   ·   每圈 1 级", f"{result['rated']}/7 rated   ·   1 level per ring"),
         17, muted, 400, "start")
    text(752, 702, tr("试用权重，无法预测录用结果", "Pilot weights. No acceptance prediction."), 16, muted, 400, "end")
    return "\n".join(parts + ["</svg>"]) + "\n"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def write_new(files):
    validate(all(not p.exists() and not p.is_symlink() for p in files),
             "Choose unused output paths / 请选择未使用的输出路径")
    validate(all(p.parent.is_dir() for p in files), "Choose existing output folders / 输出目录须已存在")
    for path, body in files.items():
        with open(path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
            f.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", help="Assessment sheet / 评阅表")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", action="store_true", help="Start an original item list / 原意见清单模板")
    mode.add_argument("--prepare", type=Path, help="Generate a sheet for this original list / 为清单生成核查表")
    mode.add_argument("--requests", type=Path, help="Match the sheet against the original list / 逐项核查")
    parser.add_argument("--out", type=Path, help="New JSON file for template or sheet / 模板或核查表另存为 JSON")
    parser.add_argument("--coverage-only", action="store_true", help="Check coverage without scores / 只核查不打分")
    parser.add_argument("--svg", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    args = parser.parse_args()
    try:
        if not args.requests:
            validate(not any((args.input, args.svg, args.report, args.coverage_only)), "Unexpected review arguments / 参数不匹配")
            obj = template() if args.template else prepare(read(args.prepare))
            body = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
            if args.out:
                validate(args.out.suffix.lower() == ".json", "Expected .json")
                write_new({args.out: body})
            else:
                print(body, end="")
            return
        validate(args.input and not args.out and not (args.coverage_only and args.svg),
                 "Supply a sheet and use --svg only for scoring / 请提供核查表，只核查时不生成评分图")
        requests, sheet = read(args.requests), read(args.input)
        result = assess(requests, sheet, args.coverage_only)
        files = {}
        if args.svg:
            validate(args.svg.suffix.lower() == ".svg", "Expected .svg")
            files[args.svg] = radar(requests, sheet, args.lang)
        if args.report:
            validate(args.report.suffix.lower() == ".md", "Expected .md")
            files[args.report] = report(requests, sheet, args.lang, args.coverage_only)
        write_new(files)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
