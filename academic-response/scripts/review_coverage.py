"""Check a source-first inventory of review requests. / 从审稿原文反查回信有无漏项。

Report physical lines, not review text. A headed answer is only a candidate match.
只给出行号。编号相符或正文非空均不能证明已答全。
"""
import argparse
from collections import defaultdict
import importlib.util
import json
from pathlib import Path
import re
import sys

SPEC = importlib.util.spec_from_file_location("reply_check", Path(__file__).with_name("reply_check.py"))
rc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rc)
require = rc.require
LIMIT = 4096
# Match only at the start of a heading. A citation later in a sentence is not an answer.
# 只识别行首编号。回答中另提到某条意见不能算作独立答复。
ROUND = re.compile(r"^(?:round\s*#?\s*(\d{1,4})|第\s*(\d{1,4})\s*轮)\b", re.I)
PERSON = re.compile(r"^(?:(?:reviewer|referee|审稿人)\s*(?:no\.?|#|第)?\s*(\d{1,4})|"
                    r"(editor|编辑))(?=$|[.:：,\s\-–—])", re.I)
ANY = r"(?:\d{1,5})(?:\.\d{1,5})*(?:[a-z]|\([a-z0-9]{1,3}\))?"
QUALIFIED = re.compile(r"^(?:rc?(\d{1,4})\s*[.:\-#]|r(\d{1,4})[\- ]?c|(?:ed|e)[.:\-#])\s*("+ANY+
                       r")(?=$|[\s:：.,，)）、|/–—\-])", re.I)
LOCAL = re.compile(r"^(?:(?:major |minor )?(?:point|comment|issue|question|意见|问题)\s*)?"
                   r"#?("+ANY+r")(?=$|[.:：\s)）、|/–—\-])",re.I)
PREFIX = re.compile(r"^(?:\x23{1,6}\s*|[-+*]\s+)?(?:\*\*)?(?:(?:response|reply) to\s+)?",re.I)
MULTI = re.compile(r"\([a-z0-9]{1,3}\)|(?<!\()\b\d{1,4}\)",re.I)
COMPOUND = re.compile(
    r"\b(?:and|also|then|but|additionally|furthermore)\s+(?:please\s+)?"
    r"(?:add|address|check|clarify|compare|correct|define|describe|discuss|explain|give|include|indicate|"
    r"justify|list|provide|quantify|remove|report|revise|show|specify|state|test|verify|why|how|whether)\b"
    r"|(?:此外|同时|另请|还请|以及|并且|并请|并)(?:请|补充|说明|解释|给出|列出|注明|修改|更正|讨论|明确|报告|核实)", re.I)
THIN = re.compile(r"^(?:(?:we )?thank(?:s| you|\s+the reviewer)(?: for [^.!?]{1,80})?"
                  r"|done|noted|addressed|revised|agreed?|tbd|to do|pending|todo|n/?a|"
                  r"(?:see|please see|refer to) .{1,120}|谢谢|感谢(?:审稿人)?|已改|见.{1,60})[.!。！ ]*$",re.I)
PLACEHOLDER = re.compile(r"\[(?: |tbd|insert .{1,60}|pending|todo|待补.{0,10})\]",re.I)
QUESTIONS = re.compile(
    r"\b(?:what|how|why|which|whether|where|when|who|to what extent)\b|"
    r"为何|为什么|如何|有何|多少|哪些|哪一|是否|何时|可否|能否",re.I)
REQUEST = re.compile(
    r"\b(?:clarify|explain|specify|discuss|report|define|comment on|justify|state|give|add|show|"
    r"compare|provide|indicate|quantify|evaluate|verify|correct|describe|include|revise|list|"
    r"please|unclear|missing|difficult to|not clear|would help|it would be|should|needs? to)\b|"
    r"请|不清楚|难以|建议|需(?:要)?|说明|解释|列出|比较|修改|核实|给出|补充|报告|定义|指出|讨论",re.I)
LIST = re.compile(r"\b(?:as well as|in addition|and|also|plus|both|respectively|along with)\b|[;；、]|以及|另请|还需|和|并|及|同时",re.I)
GENERIC = re.compile(
    r"^(?:(?:we (?:have )?|this (?:has been |is )?)(?:now )?(?:added|clarified|revised|addressed|"
    r"updated|explained|included|noted|corrected|discussed|described|reported)(?: [^.!?]{0,115})?|"
    r"(?:the )?(?:change|answer|explanation|detail)s? (?:is|are|can be found) .{1,90}|"
    r"(?:我们)?(?:已经|已)(?:补充|澄清|修改|解释|说明|更正).{0,50})[.!。！ ]*$",re.I)
NEEDS = {
    "purpose": r"\b(?:proxy|represent\w*|indicat\w*|reflect\w*|captur\w*|approximat\w*|used (?:as|to|for)|"
               r"serve\w*|allow\w*|measure\w*|estimat\w*|intended|in order to|account\w*|purpose|role)\b|用于|用以|表示|反映|衡量|代表|代理",
    "reason": r"\b(?:because|since|as|due to|given|therefore|hence|avoid\w*|prevent\w*|otherwise|"
              r"to (?:reduce|permit|allow|preserve|match|minimi[sz]e|ensure)|reason)\b|因为|由于|故|因此|为避免|以便",
    "method": r"\b(?:using|used|by|via|based on|from|per|computed|estimated|divid\w*|count\w*|"
              r"calculat\w*|fitted|applied|multipl\w*|assigned)\b|按|用|基于|通过|计算|估计",
    "status": r"\b(?:yes|no|did|have|had|was|were|performed|tested|ran|pending|not|completed|planned|"
              r"confirmed|included|available)\b|是的|已|尚|未|没有",
    "definition": r"\b(?:refers? to|means?|denote\w*|defined|represents?|is|are|was|were|correspond\w*)\b|指|定义|代表|为",
    "comparison": r"\b(?:than|compared|versus|vs|differ\w*|higher|lower|respectively|both|"
                  r"similar|whereas|contrast\w*|between|each)\b|高于|低于|相对|分别|差异|相比",
    "result": r"\d|\b(?:found|observed|estimated|higher|lower|increas\w*|decreas\w*|similar|unchanged)\b|发现|结果|上升|下降",
    "consequence": r"\b(?:impli\w*|mean\w*|affect\w*|consequen\w*|thus|therefore|remain\w*|"
                   r"limit\w*|chang\w*|would|could|may|might|bias\w*|impact\w*|interpret\w*)\b|影响|导致|意味着|可能|限制|因此",
    "location": rc.DESTINATION.pattern + r"|\b(?:p(?:p|age)?|lines?)\.?\s*\d|第.{1,6}[页行]",
    "evidence": r"\d|\b(?:data|record\w*|output|source|table|figure|cite\w*|show\w*)\b|数据|记录|依据|见图|文献",
    "action": rc.CHANGE.pattern + r"|\b(?:retained|kept|left|declin\w*|marked|labell?ed|"
              r"annotated|placed|highlighted|inserted|outlined)\b|保留|拒绝|已标注|已标出|已标明",
    "example": r"\b(?:for (?:example|instance)|e\.g\.|suppose|such as|imagine|consider)\b|\d|例如|比如|假设",
    "other": "",
}
GAP = re.compile(r"\b(?:unclear|not (?:known|available|reported|recorded|documented|confirmed|provided)|"
                 r"unknown|unconfirmed|uncertain|cannot|could not|unable to|no record|unresolved|pending|"
                 r"remains? open|missing|insufficient|unavailable)\b|无法|不确定|待核|未确认|不足|缺少|未知",re.I)


def multipart(text):
    """Surface possible lists or distinct speech acts, not a question count. / 只提示需拆分的行。"""
    if len(re.findall(r"[?？]",text))>1 or len(MULTI.findall(text))>1 or COMPOUND.search(text):
        return True
    if len(QUESTIONS.findall(text))>1:
        return True
    segments = re.split(r"[?？；;！。!]|\.(?:\s+|$)",text)
    acts = sum(bool(QUESTIONS.search(part) or REQUEST.search(part)) for part in segments)
    return bool(acts>1 or (acts and LIST.search(text)))


def answer_cues(need, answer):
    cues=[]
    if GAP.search(answer):
        cues.append("verify_gap_and_consequence")
    if GENERIC.fullmatch(answer):
        cues.append("check_edit_notice_only")
    if not re.search(NEEDS[need],answer,re.I):
        cues.append("check_answer_to_request")
    if len(answer.split())<3 and len(answer)<18:
        cues.append("inspect_short_answer")
    if "?" in answer or "？" in answer:
        cues.append("possible_question_echo")
    return cues


NOTICE = re.compile(
    r"^(?:(?:we (?:have )?|this (?:has been |is )?|(?:the )?(?:revised )?(?:section|table|figure|caption|text|"
    r"manuscript|methods|discussion|appendix)(?: [\da-z.]+)? )(?:now )?"
    r"(?:add\w*|clarif\w*|explain\w*|revis\w*|update\w*|address\w*|includ\w*|discuss\w*|detail\w*|"
    r"report\w*|describ\w*|provid\w*|give\w*|gave|specif\w*|state\w*|defin\w*|list\w*|correct\w*)|"
    r"(?:we )?(?:refer|direct) (?:you|the reader) to|(?:see|please see|as requested)\b|"
    r"(?:我们)?(?:已经|现已|已)(?:补充|澄清|修改|解释|说明|更正|列出))",re.I)
DETAIL = re.compile(
    r"\b(?:that|because|by (?:using|\w+ing)|instead of|denotes?|means?|represents?|refers? to|"
    r"to (?:estimate|reduce|allow|control|avoid|preserve|measure|prevent)|than|using|whereas|were|was|is|are|"
    r"as (?:the|a|an)|from \d|to \d|only when|per|versus|defined as)\b|(?:\d|[=≤≥%])|因为|由于|表示|定义为|用于|采用",re.I)
RECORD = re.compile(
    r"\b(?:need(?:s|ed)?|require\w*|without|depend\w* on|pending|lack\w*|await\w*|until|unless|"
    r"(?:not|no|missing|unavailable|absent|unreported|undocumented) (?:\w+ ){0,4}"
    r"(?:records?|logs?|counts?|data|results?|output|files?|list|analysis|information|values?|measurements?))\b"
    r"|需要|须有|取决于|缺少|尚缺|有待|未提供|如无",re.I)
SPECIFIC = re.compile(
    r"\b(?:\w+[- ](?:level|specific|wise)|logs?|counts?|assignments?|output|register|transcript|mapping|"
    r"raw|data|paired|individual|record\w*|results?|analysis|measurements?|table|values?|denominators?|"
    r"observations?|series|code|script|dates?|times?|formula|settings?|keys?|files?|crosswalk|labels?|"
    r"version|source|metadata|confirmation|documentation|weights?|scores?|rules?|protocol|notes?|"
    r"comparison|test|parameters?|estimates?|model|sample|criteria|run|plots?|calibration|resolution)\b"
    r"|数据|记录|表|数值|结果|文档|原图|图层|名单|样本|标准|输出|分析|代码|公式|映射|参数",re.I)
IMPACT = re.compile(
    r"\b(?:cannot (?:tell|determine|infer|estimate|rule|judge|conclude|compare|distinguish|assess|"
    r"establish|interpret|support|generalize|attribute|quantify|separate|exclude|be|know|confirm)|"
    r"(?:could|can|may|might|would) (?:not )?(?:change|affect|bias|alter|depend|increase|decrease|shift|"
    r"inflate|reduce|mask|explain|vary|reverse|overestimate|underestimate)|"
    r"preclud\w*|prevent\w*|limit\w* (?:the|our|to|interpretation)|unclear whether|"
    r"(?:effect|impact|bias|direction|size|influence|magnitude|difference|comparability|sensitivity|"
    r"robustness|reason|change|extent|contribution)\b.{0,65}\b(?:unknown|unclear|uncertain|unresolved|not known)|"
    r"does not (?:show|establish|imply|support)|no (?:claim|inference|conclusion)|"
    r"cannot be (?:inferred|determined|compared|assessed))\b|不能判断|无法(?:判断|推断|确认|比较|量化)|"
    r"影响.{0,12}(?:未知|不明)|可能(?:导致|影响)|限制了",re.I)
LACK = re.compile(
    r"\b(?:unreported|undocumented|not (?:supplied|given|shown|specified|established|clear|known|"
    r"retrievable|available|recorded|reported|provided|documented)|no (?:\w+ ){0,4}(?:logs?|information|"
    r"output|evidence|records?|results?|counts?|data)|unknown|unavailable|missing|pending|"
    r"unclear whether|without (?:the |a )?(?:raw |individual |original )?(?:data|logs?|records?|results?|counts?|files?))\b"
    r"|尚无|未(?:报告|记录|提供|给出|说明)|未知|无记录|缺少|待核|不详|不明确",re.I)
ECHO = re.compile(r"^(?:please\b|why\b|how\b|can you\b|could you\b|the reviewer (?:asks?|requests?|suggests?)\b"
                  r"|you (?:asked|requested|suggested)\b|请|审稿人(?:要求|询问))",re.I)
DEFINITION = re.compile(r"\b(?:means?|denote\w*|represents?|refers? to|is defined as|corresponds? to|is the|"
                        r"was the|are the|are defined as|stands? for|=|called|i\.e\.)\b|[=]|指|定义为",re.I)
PAIR = re.compile(r"\b(?:than|versus|vs|whereas|while|both|respectively|unlike|compared (?:with|to)|"
                  r"similar (?:in|to)|equal (?:in|to)|differ\w* (?:between|by|in|from)|no difference|"
                  r"exceed\w*|outperform\w*|as (?:much|many|large|small|often|high|low|long|fast) as)\b|高于|低于|相比|均为|分别|差异|两者",re.I)
FUNCTION = re.compile(r"\b(?:proxy for|represents?|reflects?|captures?|indicates?|approximates?|accounts? for|"
                      r"used (?:as|to|for)|serves? (?:as|to)|allows?|measures?|estimates?|weights?|"
                      r"controls? for|tracks?|isolates?|corrects? for|adjusts? for|quantifies?|"
                      r"normalizes?|identifies?|indexes|defines?|predicts?|encodes?|to (?:avoid|control|measure|"
                      r"estimate|separate|distinguish|reduce|count|identify|predict|compare))\b|"
                      r"用于|用以|表示|反映|衡量|代表|代理|控制|区分|识别",re.I)
OPEN = re.compile(r"\b(?:cannot|could not|unable to|unclear whether|remains? (?:open|uncertain|unresolved)|"
                  r"insufficient|unconfirmed)\b|无法|无法确定|尚不清楚|不足|未确认",re.I)


INSIDE = re.compile(
    r"\b(?:in(?:side)?|on|within|onto|into|directly (?:on|in)) (?:the |each |both )?"
    r"(?:(?:actual|main|corresponding|revised|individual|left|right|upper|lower) )?"
    r"(?:map|panels?|plot|fig(?:ure)?s?|graphic|chart|diagram|image|axes|axis|inset)\b"
    r"|\b(?:panel|figure|map|plot|chart|diagram|image) itself\b|图中|图上|图内|图面|坐标轴上|面板内|分图内", re.I)
OUTSIDE = re.compile(r"\b(?:caption|figure legend|text below|below the|outside|adjacent to|next to|"
                     r"accompanying text|side note|separate list|margin|footnote|sidebar|figure note|legend)\b"
                     r"|图注|图外|下方|旁边|图旁|图下|说明文字|另列", re.I)
VISUAL_TASK = re.compile(r"\b(?:labels?|labell?ed|mark(?:ed|ers?)?|identif(?:y|ied)|locate[sd]?|"
                         r"draw|show|place[sd]?|add(?:ed)?|insert(?:ed)?|indicate[sd]?|annotat\w*|"
                         r"display\w*|highlight\w*|name[sd]?|print\w*|point out|move[sd]?)\b"
                         r"|标注|标出|标明|注明|标记|画出|标示|绘制|标上|显示|加入",re.I)
EXEMPLAR = re.compile(r"\b(?:e\.g\.|for (?:example|instance)|suppose|imagine|consider|such as|"
                      r"an example (?:is|would be)|if .{1,80}(?:then|would|could))|\d|例如|比如|假设",re.I)
REMAINDER = re.compile(r"\b(?:add|show|name|include|label|mark|define|also|both|each|and|plus|compare|"
                       r"limit|if|whether|unless|including|except|why|how|note|avoid|remove|retain|"
                       r"keep|replace|what|where|when|which|example|instead|separate\w*)\b"
                       r"|还有|及|并|另|若|除外|补充|标明|提供|给出|请|是否|为什么|如何|不要|保留",re.I)


def uncovered_requests(source, asks):
    """Return private offsets, never request text. Inspect gaps inside a partly mapped paragraph."""
    spans = sorted((source.index(q),source.index(q)+len(q)) for q in set(asks))
    gaps = []
    previous = 0
    for start,end in spans+[(len(source),len(source))]:
        if start > previous:
            raw = source[previous:start]
            rest = re.sub(r"^[\s,.:：–—-]*","",raw).strip()
            if ((REMAINDER.search(rest) or QUESTIONS.search(rest) or REQUEST.search(rest)
                 or re.search(r"[?？]",rest)) and re.search(r"[^\W\d_]",rest)
                    and rest.casefold().strip(".,，。 ") not in {"please","请","and","or","also","及","并","和","以及"}):
                gaps.append([previous,start])
        previous=max(previous,end)
    return gaps


def task_fit(ask, answer):
    """Prioritize unmet placement and demonstrated examples, including seemingly complete headings."""
    out=[]
    if INSIDE.search(ask) and VISUAL_TASK.search(ask) and (not OUTSIDE.search(ask) or
            re.search(r"\b(?:and|also|both|inside|itself|directly|as well as)\b|图内|图中|图上|同时",ask,re.I)):
        if OUTSIDE.search(answer) and not any(INSIDE.search(row) and VISUAL_TASK.search(row)
                and not OUTSIDE.search(row) for row in rc.meaning.split_statements(answer)):
            out.append("outside_requested_figure")
        elif not INSIDE.search(answer):
            out.append("check_in_figure_delivery")
        if re.search(r"\b(?:map|chart|diagram|plot|image) itself\b|\b(?:in|on|inside|within) (?:the )?"
                     r"(?:map|chart|diagram|plot|image)\b|图内|图中|图面|图上",ask,re.I) and not re.search(
                r"\b(?:map|chart|diagram|plot|image|panel|axis|axes|inset|directly|inside)\b|图内|图中|图面|图上|标在图",answer,re.I):
            out.append("check_exact_artwork_location")
        if (rc.meaning.LIMITS["planned"].search(answer) or rc.meaning.NEGATIVE.search(answer)
                or OPEN.search(answer)):
            out.append("placement_still_open")
    requested = {x for x in rc.meaning.sites(ask) if x[0] in {"figure","panel","table"}}
    reported = rc.meaning.sites(answer)
    if (requested and reported and requested-reported and
            not re.search(r"\b(?:formerly|previously|renumbered|moved from)\b|原图|改为",answer,re.I)):
        out.append("verify_requested_destination")
    if re.search(r"\b(?:give|provide|show|include|add|propose|supply)\b.{0,45}\bexample\b|举例|给出.{0,5}例子",ask,re.I):
        if NOTICE.search(answer) and not EXEMPLAR.search(rc.meaning.LOCATOR.sub(" ",answer)):
            out.append("supply_example_itself")
    return out


def substantive(need, answer, target=None):
    """Only shortlist strong signs of a missing answer. A quiet row still needs reading."""
    if not answer:
        return ["locate_answer"]
    out=[]
    rows=rc.meaning.split_statements(answer)
    science=rc.meaning.LOCATOR.sub(" ",answer).strip()
    if ECHO.search(answer) and len(rows)==1 and not re.search(r"[,，]\s*(?:we|this|it)\b",answer,re.I):
        out.append("request_instead_of_answer")
    if target and not rc.meaning.literal(answer,target):
        out.append("locate_requested_object")
    if need not in ("action","location","other") and rows and all(
            NOTICE.search(row) and not DETAIL.search(rc.meaning.LOCATOR.sub(" ",row)) for row in rows):
        out.append("action_without_content")
    if need=="example" and not EXEMPLAR.search(science):
        out.append("check_concrete_example")
    if need in ("action","location"):
        if not re.search(NEEDS[need],answer,re.I) and not OPEN.search(answer) and not LACK.search(answer):
            out.append("check_requested_"+need)
        return out
    gap=LACK.search(answer) or (OPEN.search(answer) and not re.search(r"\bcannot (?:infer|conclude|be generalized|"
            r"rule out|establish)\b",answer,re.I))
    if gap and need!="other":
        if not IMPACT.search(answer):
            out.append("what_cannot_be_concluded")
        if not (RECORD.search(answer) and SPECIFIC.search(science)):
            out.append("identify_decisive_record")
        return out
    if need=="reason" and not (rc.meaning.REASON.search(answer) or
                              re.search(r"\bwithout\b.+\b(?:would|could|might|cannot|may)\b",answer,re.I) or
                              re.search(r"因为|由于|故|因此|为避免|以便|\b(?:so|given|as a consequence)\b",answer,re.I)):
        out.append("supply_rationale")
    if need=="purpose" and not FUNCTION.search(science):
        out.append("supply_role")
    if need=="comparison" and not (PAIR.search(science) or len(rc.meaning.quantities(science))>=2):
        out.append("check_both_sides")
    if need=="result" and not re.search(NEEDS["result"],science,re.I) and not rc.meaning.directions(science):
        out.append("locate_finding")
    if need=="definition" and not DEFINITION.search(science) and NOTICE.search(answer):
        out.append("give_definition")
    if need=="consequence" and not (IMPACT.search(answer) or
                                  re.search(NEEDS["consequence"],science,re.I) or rc.meaning.directions(science)):
        out.append("explain_impact")
    if need=="method" and not re.search(NEEDS["method"],science,re.I) and (NOTICE.search(answer) or
            re.search(r"\b(?:now|already|as|further) (?:clearly |fully |explicitly )?(?:clear|explained|stated|specified|described|reported|clarified)\b",answer,re.I)):
        out.append("give_procedure")
    if target and not out:
        # A reason for a different object on the same line cannot safely close this row.
        clauses=[p for row in rows for p in re.split(r"[;；]|\b(?:whereas|while|but)\b|但|而",row,flags=re.I) if p.strip()]
        local=[s for s in clauses if rc.meaning.literal(s,target)]
        if local and len(local)<len(clauses) and substantive(need," ".join(local)):
            out.append("check_which_object")
    return out


def direct(part, candidates, dst):
    need,raw=part["need"],part["answer"]
    require(type(need) is str and need in NEEDS and (raw is None or
            (type(raw) is str and raw.isprintable() and 1<=len(raw)<=2048 and raw.strip())))
    if raw is None:
        return [],["no_answer_clause"]
    answer=rc.normalized(raw)
    require(not rc.RISK.search(answer))
    # Bind a clause to a real body line. Do not bridge a heading or invent a composite quotation.
    # 保留实际所在行，不跨标题拼接、不接受删文。
    matches=[]
    for i in candidates:
        text=dst[i-1]
        if rc.RISK.search(text):
            try:
                _,text=rc.project(text)
            except ValueError:
                continue
        text=rc.normalized(text)
        if rc.occurs(text,answer):
            matches.extend([i]*min(2,text.count(answer)))
    if len(matches)!=1:
        return [],["ambiguous_answer_clause" if matches else "missing_answer_clause"]
    return matches,answer_cues(need,answer)


def numbered(value):
    return re.sub(r"\d+",lambda match: str(int(match[0])),value.lower()).replace("(","").replace(")","")


def headings(lines):
    turn, speaker = 1, ""
    labels, controls, payload = {}, set(), {}
    for i, raw in enumerate(lines,1):
        t = raw.strip()
        if not t or t.startswith(">"):
            continue
        plain = PREFIX.sub("", t, 1).replace("**","").strip()
        round_id = ROUND.match(plain)
        if round_id:
            turn = int(round_id[1] or round_id[2])
            speaker = ""
            controls.add(i)
            plain = plain[round_id.end():].lstrip(" .:：-–—")
        person = PERSON.match(plain)
        if person:
            speaker = "r"+str(int(person[1])) if person[1] else "editor"
            controls.add(i)
            plain = plain[person.end():].lstrip(" .:：-–—,")
        q = QUALIFIED.match(plain)
        if q:
            who = "r" + str(int(q[1] or q[2])) if q[1] or q[2] else "editor"
            labels[i] = (turn, who, numbered(q[3]))
            rest = plain[q.end():]
        else:
            item = LOCAL.match(plain)
            if not item:
                continue
            rest = plain[item.end():]
            # Without a word prefix, avoid counting result values as new headings.
            # 无文字前缀时，不把句首小数或年份当作新标题。
            if (item.start(1) == 0 and
                    (len(item[1].split(".")[0]) > 3 or (rest and rest[0] not in ".)）:：、–—-|/"))):
                continue
            labels[i] = (turn, speaker or "local", numbered(item[1]))
        payload[i] = rest.lstrip(" .:：)、）|/-–—")
    return labels, controls, payload


def repeated(headers):
    positions = defaultdict(list)
    for pos,key in headers.items():
        positions[key].append(pos)
    return sorted(i for lines in positions.values() if len(lines)>1 for i in lines)


def body_candidate(raw):
    t = raw.strip()
    if not t or t.startswith((">", "#")) or PLACEHOLDER.search(t):
        return False
    if re.match(r"^(?:\*\*)?(?:notes? (?:to|for) (?:the )?authors?|author notes?|internal notes?|"
                r"写给作者|作者备注|内部备注|给作者的说明|作者待办)\s*[:：]",t,re.I):
        return False
    t = re.sub(r"~~[^~]*~~","",t).replace("**","").strip()
    t = re.sub(r"^(?:response|reply|answer|答复|回复)\s*[:：]\s*","",t,flags=re.I)
    return bool(any(c.isalnum() for c in t) and not THIN.fullmatch(t))


def interval(bounds, lines):
    require(type(bounds) is list and len(bounds)==2 and all(type(i) is int for i in bounds))
    a,b = bounds
    require(1<=a<=b<=len(lines) and b-a<512)
    return range(a,b+1)


def mappings(plan, src, dst, original, bodies, owner):
    require(type(plan) is list and len(plan)<=LIMIT)
    assigned, replies, excluded, missing, different = set(), defaultdict(int), [], [], []
    total=0
    inspected,by_answer,review=[],defaultdict(list),[]
    priority,needs_quote,unmapped,skipped=[],[],[],[]
    by_request=defaultdict(list)
    mapped_size=0
    for entry in plan:
        require(type(entry) is dict and set(entry) in ({"source","parts"},{"source","skip"}))
        lines=interval(entry["source"],src)
        require(not assigned.intersection(lines) and any(src[i-1].strip() for i in lines))
        assigned.update(lines)
        heads=[original[i] for i in lines if i in original]
        require(len(heads)<=1)
        if "skip" in entry:
            require(entry["skip"] in ("context","outside","duplicate","heading"))
            excluded.append(dict(source=entry["source"],reason=entry["skip"]))
            skipped.extend(i for i in lines if REQUEST.search(src[i-1]) or QUESTIONS.search(src[i-1])
                           or VISUAL_TASK.search(src[i-1]) or re.search(r"[?？]",src[i-1]))
            continue
        requests=entry["parts"]
        require(type(requests) is list and 1<=len(requests)<=64)
        total+=len(requests)
        require(total<=LIMIT*2)
        asks=[]
        for n, bounds in enumerate(requests,1):
            index=[lines.start,n]
            part=bounds if type(bounds) is dict else None
            if part is not None:
                require({"need","reply","answer"}<=set(part)<={"need","reply","answer","ask","target"})
                if "ask" in part:
                    q=part["ask"]
                    require(type(q) is str and q.isprintable() and 1<=len(q)<=2048 and any(c.isalnum() for c in q))
                    q=rc.normalized(q)
                    source=rc.normalized(rc.excerpt(src,entry["source"]))
                    require(rc.occurs(source,q) and source.count(q)==1)
                    asks.append(q)
                    by_request[(lines.start,q)].append(index)
                if "target" in part:
                    key=part["target"]
                    require("ask" in part and type(key) is str and key.isprintable() and
                            1<=len(key)<=160 and any(c.isalnum() for c in key) and rc.occurs(q,rc.normalized(key)))
                bounds=part["reply"]
            candidates=[] if bounds is None else [i for i in interval(bounds,dst) if i in bodies]
            if part is not None:
                mapped_size+=sum(len(dst[i-1]) for i in candidates)
                require(mapped_size<=16*rc.MAX_FILE)
                candidates,cues=direct(part,candidates,dst)
                if candidates:
                    by_answer[rc.normalized(part["answer"]).casefold()].append(index)
                if "ask" not in part:
                    needs_quote.append(index)
                signals=substantive(part["need"],rc.normalized(part["answer"]) if candidates else None,
                                    part.get("target"))
                if candidates:
                    actual=dst[candidates[0]-1]
                    if rc.RISK.search(actual):
                        _,actual=rc.project(actual)
                    if rc.meaning.clipped(rc.normalized(actual),rc.normalized(part["answer"])):
                        signals.append("read_answer_qualifier")
                if candidates and "ask" in part and text_key(q)==text_key(part["answer"]):
                    signals.append("repeated_request")
                if candidates and "ask" in part:
                    signals.extend(task_fit(q,rc.normalized(part["answer"])))
                if heads and any(owner.get(i)!=heads[0] for i in candidates):
                    signals.append("verify_recipient")
                if signals:
                    priority.append(index)
                inspected.append(dict(part=index,need=part["need"],answer_lines=candidates,cues=cues,
                                      ask_mapped="ask" in part, target_mapped="target" in part, substance=signals))
                if cues:
                    review.append(index)
            else:
                needs_quote.append(index)
            if not candidates:
                missing.append(index)
                continue
            if heads and any(owner.get(i)!=heads[0] for i in candidates):
                different.append(index)
            for i in candidates:
                replies[i]+=1
        if asks:
            gaps=uncovered_requests(source,asks)
            if gaps:
                unmapped.append(dict(source=entry["source"],offsets=gaps))
    return dict(answer_checks=inspected,inspect_answers=review,range_only_parts=total-len(inspected),
                inspect_unquoted_requests=unmapped,inspect_excluded_requests=skipped,
                inspect_substance_first=priority,parts_without_ask=needs_quote,
                shared_requests=[v for v in by_request.values() if len(v)>1],
                shared_answer_parts=[v for v in by_answer.values() if len(v)>1],
                unmapped_source_lines=[i for i,s in enumerate(src,1) if s.strip() and i not in assigned],
                excluded=excluded,declared_parts=total,unanswered_parts=missing,other_point=different,
                shared_reply_lines=sorted(i for i,n in replies.items() if n>1),
                unmapped_reply_body=sorted(bodies-replies.keys()))


def text_key(raw):
    s = raw.strip().strip('"“”').replace("**", "")
    s = re.sub(r"^(?:response|reply|answer|答复|回复)\s*[:：]\s*", "", s, flags=re.I)
    return rc.normalized(s).casefold()


def audit(source, reply=None, plan=None, changes=None):
    src = rc.lines_of(source)
    src_lines = [i for i,t in enumerate(src, 1) if t.strip()]
    original, _, payload = headings(src)
    require(src_lines and len(original) <= LIMIT)
    hints = [i for i in src_lines if multipart(payload.get(i,src[i-1]))]
    questions = {text_key(payload.get(i, src[i-1])) for i in src_lines}
    dst = [] if reply is None or not reply.strip() else rc.lines_of(reply)
    labels, controls, _ = headings(dst)
    require(len(labels) <= LIMIT)
    owner, bodies, answered, copied = {}, {}, set(), []
    current = None
    for i, raw in enumerate(dst, 1):
        if i in controls or i in labels:
            current = i if i in labels else None
        elif body_candidate(raw):
            phrase = text_key(raw)
            if phrase in questions:
                copied.append(i)
                continue
            if current:
                answered.add(current)
                owner[i] = labels[current]
            bodies[i] = phrase
    targets = {v: i for i, v in labels.items()}
    known = set(original.values())
    ambiguous = set(repeated(original))
    duplicates = set(repeated(labels))
    paired = [[i, targets[k]] for i, k in original.items()
              if i not in ambiguous and k in targets and targets[k] not in duplicates]
    result = dict(source_lines=src_lines, source_headers=sorted(original),
                  check_edit_notice_lines=[i for i in bodies if GENERIC.fullmatch(bodies[i])],
                  inspect_open_gaps=[i for i in bodies if GAP.search(bodies[i])],
                  possible_multi_without_label=[i for i in hints if i not in original],
                  unlabelled_lines=[i for i in src_lines if i not in original],
                  possible_multi_part_lines=hints, copied_question_lines=copied,
                  reused_body_lines=repeated(bodies), paired_headers=paired,
                  repeated_source_headers=sorted(ambiguous), repeated_reply_headers=sorted(duplicates),
                  missing_header_lines=([i for i,k in original.items() if k not in targets]
                                        if reply is not None else None),
                  unknown_reply_headers=[i for i,k in labels.items() if k not in known],
                  thin_reply_headers=sorted(set(labels)-answered), reply_headers=sorted(labels),
                  inspect_markup_lines=(rc.marks.scan(changes) if changes is not None else None),
                  inspect_deletion_lines=(rc.marks.deletion_lines(changes) if changes is not None else None),
                  plan_supplied=plan is not None, coverage_verified=False, meaning_verified=False,
                  render_verified=False, manual_review_required=True)
    if plan is not None:
        require(reply is not None)
        result.update(mappings(plan, src, dst, original, set(bodies), owner))
        hinted=set(hints)
        result["inspect_unsplit_source"]=[line for row in plan if len(row.get("parts", []))<2
                                         for line in interval(row["source"],src) if line in hinted]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("review",type=Path)
    p.add_argument("reply",type=Path,nargs="?")
    p.add_argument("--map",type=Path,help="Private source and part ranges / 本地原文与子问行号对应表")
    p.add_argument("--changes",type=Path,help="Screen revision marks / 扫描修订标记")
    opt=p.parse_args()
    try:
        paths=[f for f in [opt.review,opt.reply,opt.changes] if f is not None]
        data=rc.read_files(paths,minimum=1)
        plan=None
        if opt.map:
            require(not opt.map.is_symlink() and opt.map.is_file() and
                    0<opt.map.stat().st_size<=rc.MAX_PLAN and
                    opt.map.suffix.lower() in (".json",".txt") and not any(opt.map.samefile(f) for f in paths))
            plan=json.loads(opt.map.read_text(encoding="utf-8-sig"),object_pairs_hook=rc.fields)
            require(type(plan) is list)
        report=audit(data[0],data[1] if opt.reply else None,plan,data[-1] if opt.changes else None)
    except (OSError,ValueError,RecursionError,OverflowError,UnicodeError):
        p.error("Check UTF-8 inputs and 1-based lines / 请核对本地纯文本和从 1 起的行号清单")
    print(json.dumps(report))


if __name__=="__main__":
    main()
