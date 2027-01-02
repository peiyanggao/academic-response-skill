"""Read-only cues for selected English claims. / 提示英文学术断言中需复查的变化。

Used by reply_check. No inference of support, provenance or complete coverage.
由 reply_check 调用。只返回位置和提示，不返回原文，不给出科学结论。
"""
import re
from collections import Counter

# Cues are deliberately asymmetric. A narrower claim may be fully justified.
# 从证据到回信检查是否丢失限定。改写也可能合理。
def cue(words):
    return re.compile(r"\b(?:" + words + r")\b", re.I)


LIMITS = {
    "uncertainty": cue(r"may|might|could|possibly|possible|potential(?:ly)?|appears?|seems?|suggests?|"
                       r"tentative(?:ly)?|unclear|uncertain|plausible|hypothes\w*|presumably|likely|"
                       r"preliminary|cannot exclude|cannot rule out|would|if|perhaps|unclear whether"),
    "scope": cue(r"only|limited to|restricted to|subset|subgroup|among|except|within|under|conditional on|"
                 r"for those|after adjustment|before adjustment|unless|subject to|at most|at least|"
                 r"when|whenever|assuming|excluding|provided that|as long as|in the absence of"),
    "approximation": re.compile(r"[~≈]|\b(?:about|roughly|approx\w*|nearly|around)\b", re.I),
    "reporting": cue(r"unreported|unrecorded|unavailable|(?:not|no) (?:\w+ ){0,3}(?:documented|reported|recorded|known|described|specified|available)|"
                     r"cannot (?:verify|determine|establish|confirm)|unknown|not clear"),
    "planned": cue(r"propos\w*|plan(?:ned|ning|s)?|would|should|pending|await\w*|draft|will|intend\w*|"
                   r"subject to approval|future|to be (?:tested|confirmed|checked)"),
}
NEGATIVE = re.compile(r"\b(?:not|no|never|neither|without|lacks?|cannot|unable|none|absence|failed to|unavailable|false|incorrect|untrue)\b|n['’]t\b", re.I)
ABSOLUTE = cue(r"all|every|always|each|universally|entire|throughout|invariably|proves?|definitive\w*")
CAUSE = cue(r"caus(?:al|ally|e[sd]?|ing)|driv(?:e[sn]?|ing)|drove|led to|leads? to|produced|"
            r"prevent\w*|induc\w*|due to|result(?:s|ed)? in|account(?:s|ed)? for|attribut\w*")
MEASURE = {
    "mean": cue("means?|average[sd]?"), "median": cue("medians?"), "rate": cue("rates?"),
    "total": cue("totals?|sum"), "count": cue("counts?|number of"), "proportion": cue("proportions?|prevalence|fraction|share"),
    "relative": cue("relative|percent change|percentage change"), "points": cue("percentage points?"),
    "estimate": cue("estimated|estimated from|predicted|modelled|modeled|simulated|projected|inferred"),
    "observed": cue("recorded|observed|measured|empirical"),
    "risk": cue("risks?"), "odds": cue("odds"), "hazard": cue("hazards?"),
    "se": cue("standard errors?|SE|SEM"), "sd": cue("standard deviations?|SD"),
    "ci": cue("confidence intervals?|CIs?"), "pi": cue("prediction intervals?"),
    "sample": cue("per (?:sample|trial|test|record|visit|event|observation)"),
    "adjusted": cue(r"adjusted|standardized|standardised|conditional"),
    "unadjusted": cue(r"unadjusted|crude|unstandardized|unstandardised"),
    "difference": cue(r"difference(?:s)? in|absolute change|change in"),
    "ratio": cue(r"ratios?|fold change"),
    "person": cue("per (?:person|subject|user|participant|patient)"),
    "trial": cue("per (?:trial|test|attempt)"), "visit": cue("per visit"),
    "event": cue("per event"), "record": cue("per (?:record|observation)"),
}
UP = cue(r"higher|greater|increas\w*|rose|ris(?:e[sn]?|ing)|larger|above|exceed\w*|more|longer|faster|"
         r"improv\w*|rais\w*|grow\w*|grew|positive(?:ly)?|upward|outperform\w*")
DOWN = cue(r"lower\w*|declin\w*|decreas\w*|reduc\w*|fell|fall\w*|dropped|smaller|below|fewer|less|shorter|"
           r"slower|negative(?:ly)?|downward|worse|shortened|shorten")
FLAT = cue(r"unchanged|constant|no (?:change|difference|effect)|unaffected|equivalent|stable")
STRONG = cue(r"significan(?:t(?:ly)?|ce)|conclusive\w*|reliable|robust(?:ly)?|consistent(?:ly)?|negligible|equivalent|"
             r"identical|unchanged|validated|verified|confirmed|demonstrat\w*|establish\w*|resolved")
INTENT = cue(r"intend\w*|meant|our (?:aim|goal|purpose|intention)|we (?:chose|selected|decided|assumed|wanted|sought)|"
             r"we (?:did|used|included) .{1,45} (?:to|because)")
FIG = cue(r"fig(?:s|ures?)?|panel[s]?|plots?|artwork|legends?|keys?|captions?|symbols?|curves?|shading|layers?")
DEFINE = cue(r"correspond\w*|denot\w*|represent\w*|depict\w*|indicate\w*|encode\w*|removed|deleted|"
             r"identif\w*|defin\w*|label\w*|keyed|assign\w*|symbol\w*|shad\w*|legend|added (?:a |the )?key|"
             r"(?:dots?|points?|curves?|lines?|markers?|areas?|symbols?|colou?rs?|arrows?) (?:are|show\w*|mean\w*)")
COMPARISON = cue(r"(?:greater|higher|larger|more|lower|smaller|fewer|less|faster|slower|longer|shorter) than|than|"
                 r"exceed\w*|outperform\w*|versus|vs|compared (?:with|to)|predict(?:s|ed)?|"
                 r"caus(?:e|es|ed)|preced(?:e[ds]?|ing)|follow(?:ed|s|ing)?|before|after|led to|"
                 r"assigned to|assigned by|measured by|mapped to|attributed to|used to predict|because(?: of)?|due to|owing to")
PRIOR = cue(r"preced(?:e[ds]?|ing)|before|earlier than|prior to")
LATER = cue(r"follow(?:ed|s|ing)?|after|later than|subsequent to")
WINDOW = cue(r"spring|summer|autumn|winter|weekday\w*|weekend\w*|monthly|annual\w*|quarter\w*|"
             r"daily|daytime|nighttime|baseline|at entry|follow[- ]up|pre[- ]\w+|post[- ]\w+|"
             r"(?:at|during|after|by|before|for|within|over)\s+(?:the )?(?:first |last )?(?:\d+(?:\.\d+)?[- ]*)?"
             r"(?:hour|second|day|month|week|year)s?")
FOCUS = cue(r"only|solely|just|exclusively|not|never|no")
STOP = set(("we our has have had are were was is be been and a an the in at for with by to of from on this that "
            "as now current manuscript revision revised text section passage paragraph draft added add "
            "updated changed removed corrected specified clarified explained included states state explains describes "
            "describe described show showed shows shown report reports reported data results table abstract methods "
            "discussion conclusions material supplement caption legend figure fig panel notes note see as indicates "
            "proposed replacement file version provided supplied").split())
TOKEN = re.compile(r"[^\W\d_]+(?:[-/][^\W\d_]+)*", re.UNICODE)
NUMBER = re.compile(r"(?:(<=|>=|[=<>≤≥~≈±])[ \t]*|(?<![\w.+−-]))([+−-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[Ee][−+-]?\d+)?)"
                    r"(?:[ \t]*(%|‰|°[CF]|kg|mg|mL|mV|µm|μm|mm|cm|km|m|s|ms|h|days?|years?)(?!\w))?")
LOCATOR = re.compile(r"(?i)\b(?:fig(?:ure)?s?|tables?|sec(?:tion)?s?|lines?|pages?|pp?\.|panels?|eq(?:uation)?s?)[.]?\s*"
                     r"[s]?\d+(?:\.\d+)*[a-z]?\b(?:\s*[-–—]\s*[s]?\d+(?:\.\d+)*[a-z]?\b)?")


def words(text):
    return [w.lower() for w in TOKEN.findall(LOCATOR.sub(" ", text)) if w.lower() not in STOP or w == "A"]


def measures(text):
    return {name for name, pattern in MEASURE.items() if pattern.search(text)}


def quantities(text):
    text = re.sub(r"([+−-])[ \t]+(?=[\d.])",r"\1",LOCATOR.sub(" ", text))
    return Counter(({"<=":"≤",">=":"≥"}.get(s,s), n.replace("−", "-"), u) for s,n,u in NUMBER.findall(text))


def role_order(left, right):
    # Only one explicit relation. Flag possible changes and leave voice to the reader.
    # 仅提示显式可比较的左右项，仍须读者核实语态和比较范围。
    def sides(text):
        split = COMPARISON.split(text)
        if len(split) != 2:
            return None
        a,b = (set(words(part)) for part in split)
        return a - b, b - a
    a,b = sides(left), sides(right)
    if not (a and b):
        return ""
    same_order=bool(a[0] & b[0] and a[1] & b[1])
    swapped=bool(a[0] & b[1] and a[1] & b[0])
    def relation(text):
        if PRIOR.search(text) and not LATER.search(text):
            return 1
        if LATER.search(text) and not PRIOR.search(text):
            return -1
        if "than" in text.lower() and bool(UP.search(text))!=bool(DOWN.search(text)):
            return 2 if UP.search(text) else -2
        return 0
    first,second=relation(left),relation(right)
    if first and first==-second:
        if same_order:
            return "possible_role_reversal"
        if swapped:
            return "review_mirrored_comparison"
    return "possible_role_reversal" if swapped else ""


def directions(s):
    return {i for i,rx in enumerate((UP,DOWN,FLAT)) if rx.search(s)}


def reordered(claim, source):
    # Same vocabulary can conceal a different allocation. Ignore intact reordered sentences.
    # 记录相同用词下可能改变的分配，完整句子整体移位除外。
    a,b=words(claim),words(source)
    if len(a)<3 or a==b:
        return ""
    def chunks(text):
        return [part.strip() for part in re.split(r"[;!?]|\.(?=\s|$)|\b(?:and|whereas|while|but)\b",text,flags=re.I)
                if part.strip()]
    c,s=chunks(claim),chunks(source)
    if min(len(c),len(s))>=2 and max(len(c),len(s))<=12:
        # Check when the same predicates appear in both excerpts but refer to different subjects.
        # 总体有相同的方向和限定时，逐分句查归属。
        def groups(rows):
            result={}
            repeated=set()
            for row in rows:
                toks=words(row)
                if toks:
                    head=toks[0]
                    if head in result:
                        repeated.add(head)
                    result[head]=(directions(row),bool(LIMITS["uncertainty"].search(row)))
            return {k:v for k,v in result.items() if k not in repeated}
        one,two=groups(c),groups(s)
        common=one.keys() & two.keys()
        if len(common)>=2 and any(one[k]!=two[k] for k in common):
            return "check_predicate_target"
    if Counter(a)!=Counter(b):
        return ""
    clauses=lambda items: Counter(tuple(words(part)) for part in items)
    if clauses(c)==clauses(s):
        return ""
    return "check_assignment_or_scope" if min(len(c),len(s))>=2 else "review_word_order"


def qualifier_order(text):
    # A widening or reversal may have no lexical novelty, e.g. "not all" and "all ... not".
    terms = [t.lower() for t in TOKEN.findall(text)]
    return [(v, terms[i+1] if i+1<len(terms) else "") for i,v in enumerate(terms) if FOCUS.fullmatch(v)]


def compare(claim, source):
    """Suggest contrasts, never a score. / 提示可能变化的维度，不计分。"""
    out = []
    for name, pattern in LIMITS.items():
        if pattern.search(source) and not pattern.search(claim):
            out.append(name + "_missing")
    if bool(NEGATIVE.search(claim)) != bool(NEGATIVE.search(source)):
        out.append("negation_changed")
    for name, pattern in (("cause",CAUSE), ("universal",ABSOLUTE), ("strength",STRONG), ("intent",INTENT)):
        if pattern.search(claim) and not pattern.search(source):
            out.append(name + "_needs_source")
    if measures(claim) - measures(source):
        out.append("check_quantity_or_measurement")
    if directions(claim) - directions(source):
        out.append("direction_needs_source")
    relation=role_order(claim,source)
    if relation:
        out.append(relation)
    else:
        order=reordered(claim,source)
        if order:
            out.append(order)
    if FOCUS.search(claim) and FOCUS.search(source) and qualifier_order(claim)!=qualifier_order(source):
        out.append("check_qualifier_target")
    claim_lower=claim.casefold()
    if any(v.casefold() not in claim_lower for v in WINDOW.findall(source)):
        out.append("check_window")
    if relation!="review_mirrored_comparison" and (PRIOR.search(claim) or LATER.search(claim)) and (
            bool(PRIOR.search(claim))!=bool(PRIOR.search(source)) or
            bool(LATER.search(claim))!=bool(LATER.search(source))):
        out.append("check_sequence")
    quantities_claim, quantities_src = quantities(claim), quantities(source)
    if quantities_claim - quantities_src:
        out.append("check_number_unit_or_bound")
    if quantities_src - quantities_claim and (measures(claim) or directions(claim)):
        out.append("review_omitted_quantity")
    if len(quantities_claim)>1 and quantities_src == quantities_claim and list(quantities_src)!=list(quantities_claim):
        out.append("check_value_assignment")
    if FIG.search(claim) and DEFINE.search(claim):
        out.append("trace_mark_and_inclusion")
    if FIG.search(claim) and LIMITS["uncertainty"].search(claim) and not LIMITS["uncertainty"].search(source):
        out.append("check_definitive_label")
    # Count terms to inspect without printing them. / 仅给出需复核的新增实词数量，不显示内容。
    vocabulary = set(words(source))
    novel = sum(token not in vocabulary for token in words(claim))
    if novel:
        out.append("check_new_terms")
    priority=[x for x in out if x not in ("check_new_terms","review_mirrored_comparison","review_word_order",
                                          "review_omitted_quantity")]
    return dict(cues=out, priority=priority, new_term_count=novel, manual_review_required=True)


def require(ok):
    if not ok:
        raise ValueError("Check the clause or layer / 核对分句或图层依据")


def pair(mapping, reply, live, normalize):
    require(type(mapping) is dict and set(mapping)=={"claim","source"})
    result = []
    for key, text in (("claim", reply), ("source", live)):
        value = mapping[key]
        require(type(value) is str and value.isprintable() and 0 < len(value) <= 2048)
        value = normalize(value)
        require(value and any(c.isalnum() for c in value) and text.count(value)==1)
        at = text.index(value)
        # Never let "5" inside "-5" or "likely" inside "unlikely" isolate a false phrase.
        # 不截断数字、英文词或比较符号。
        pre,post = text[:at],text[at+len(value):]
        require(not (pre and value[0].isascii() and value[0].isalnum() and
                     ((pre[-1].isascii() and pre[-1].isalnum()) or pre[-1]=="_")))
        require(not (post and value[-1].isascii() and value[-1].isalnum() and
                     ((post[0].isascii() and post[0].isalnum()) or post[0]=="_")))
        if value[0].isdigit():
            require(not pre or pre[-1] not in "−+-.<≥≤>,≈=±")
        if value[-1].isdigit():
            require(not re.match(r"[%‰]|\.\d|,\d",post))
        result.append(value)
    return result


def overlap(a,b):
    return a is not None and b is not None and a[0]==b[0] and a[1]<=b[2] and b[1]<=a[2]


def trace(layer, job, files, read):
    """References to independent evidence for TWO decisions about the same mark.
    一个符号的含义和归属独立记录。材料存在不代表内容得到确认。
    """
    require(type(layer) is dict and {"edit","identity","inclusion"} <= set(layer) <= {"edit","identity","inclusion","panel","mark"})
    for key in ("panel","mark"):
        if key in layer:
            require(type(layer[key]) is str and layer[key].isprintable() and 1<=len(layer[key])<=160 and layer[key].strip())
    if "panel" in layer:
        require(len(sites(layer["panel"]))==1)
    require(layer["edit"] in ("assign","remove","preserve","display"))
    changes = layer["edit"] in ("assign","remove")
    issues, locations = [], {}
    for key in ("identity","inclusion"):
        source = layer[key]
        tag = key + "_"
        if source is None:
            issues.append(tag+"open")
            continue
        require(type(source) is dict and set(source)=={"at","basis"})
        require(source["basis"] in ("record","confirmation","inference","conflict"))
        place = source["at"]
        data = read(files, place)
        locations[key] = place
        if any(overlap(job.get(field),place) for field in ("live","after")):
            issues.append(tag+"points_to_edit")
        if "panel" in layer:
            target=sites(layer["panel"])
            available=sites(data)
            if not target <= available:
                issues.append(tag+("different_panel" if available else "panel_unspecified"))
            elif any(k==t and v!=u for k,v in available for t,u in target):
                issues.append(tag+"multiple_panels")
        if "mark" in layer and not literal(data, layer["mark"]):
            issues.append(tag+"mark_unspecified")
        if source["basis"] in ("inference","conflict"):
            issues.append(tag+source["basis"])
        if re.search(r"~~|\*\*",data) or LIMITS["uncertainty"].search(data) or NEGATIVE.search(data):
            issues.append(tag+"check_context")
        if re.search(r"可能|推测|待核|似乎|未经确认|不清楚|尚未",data):
            issues.append(tag+"check_source_language")
        if re.search(r"\b(?:another|similar|other|adjacent|neighbou?ring) (?:plot|panel|figure)\b|相邻分图|相似面板",data,re.I):
            issues.append(tag+"check_same_panel")
    if "panel" in layer and ("mark" not in layer or not any(ch.isalnum() for ch in layer["mark"])):
        issues.append("specify_mark")
    if "mark" in layer and "panel" not in layer:
        issues.append("specify_panel")
    return dict(edit=layer["edit"], evidence=locations, cues=issues,
                hold_meaning_change=changes and bool(issues), support_verified=False,
                manual_review_required=True)


# Read the selected statement before its neighbours. Keep diagnostics distinct
# from the general vocabulary screen. / 把指定答句和相邻句的提示分开。
BOUNDARY = re.compile(r"(?<=[!?。！？])\s*|(?<!Fig\.)(?<!Sec\.)(?<!Eq\.)(?<!vs\.)(?<!e\.g\.)(?<!i\.e\.)(?<!Dr\.)"
                      r"(?<=\.)\s+(?=[A-Z0-9])")
CONDITION = cue(r"unless|except|among|under|if|when|before|after|only|until|provided|without|excluding|despite")
REASON = cue(r"because|since|due to|therefore|hence|owing to|as a result|so that|otherwise|"
             r"(?:to|for) (?:avoid|prevent|reduce|retain|ensure|permit|minimi[sz]e|preserve|match|allow|limit)\w*|"
             r"reason (?:is|was)|explain\w* by|attribut\w* to|led to|caus(?:ed|es)|resulted in")
WHY = cue(r"(?:explain\w*|clarif\w*|discuss\w*|outlin\w*|describ\w*|specif\w*|state\w*) (?:why|the (?:reason|rationale))|"
          r"justif(?:y|ies|ied)|give[sn]? (?:the |a )?(?:rationale|reason)")
TEST = re.compile(r"\b(?:p(?:[- ]value)?\s*(?:[<≥>≤=]|of\s+)\s*=?\s*\.?\d|significan(?:t(?:ly)?|ce)\b)", re.I)
PERCENT = re.compile(r"[%‰]|\b(?:share|percentage|percent|fraction|proportion)s?\b", re.I)
DID = cue(r"reran|reanaly[sz]ed|recalculated|recomputed|remeasured|performed|replicated|validated|repeated|tested")
WORK = cue(r"we (?:have )?(?:now )?(?:added|introduced|inserted|replaced|changed|removed|corrected|expanded|revised|updated)"
           r"|(?:was|were|has been|have been) (?:now )?(?:added|removed|corrected|revised)|now (?:shows?|states?|specifies)")
CAPTION = cue(r"captions?|figure legends?")
ARTWORK = cue(r"axis|axes|artwork|plotted|colou?red|shaded|in the plot|on the plot|on the figure|on the axis")
GROUP = cue(r"per|among|for|of|in|only|by|under|within|at")
EXPLANATORY = cue(r"explain\w*|rationale|reason\w*|justif\w*|stated|described")
DETECTION = cue(r"detect\w*|undetectable|observ\w*|identif\w*|evidence|indication|demonstrat\w*|measurable|(?:non[- ]?)?significan\w*|"
                r"reliable|exclude\w*|rule\w* out|discern\w*|sufficient (?:data|power)")
NULL = cue(r"no (?:\w+ ){0,3}(?:effect|difference|association|change|influence|impact|relation\w*|risk|bias|trend|signal)|"
           r"unaffected|equivalent|identical|unchanged|the same|did not (?:change|differ|affect|alter)|"
           r"absen(?:ce|t)|does not (?:exist|affect|change)|never occur\w*")
TARGET = re.compile(r"\b(fig(?:ure)?|panel|table|section|sec|appendix|supplement|eq(?:uation)?)"
                    r"s?\.?\s*([s]?\d+(?:\.\d+)*(?:\([a-z]\)|[a-z])?|\([a-z]\)|[a-z])(?=\W|$)", re.I)
NAMES = cue(r"abstract|introduction|methods|discussion|conclusions?|appendix|supplement|captions?|legends?|results section")
PLURAL_SITE = cue(r"sections|figs|figures|tables|panels|captions|legends|appendices|throughout|everywhere|"
                  r"(?:both|all|every|each) (?:sections?|sites?|panels?|occurrences?|places?|instances?|files?|locations?)")
ID_LIST = re.compile(r"\s*(?:[–—-]|,?\s+(?:to|and|&)|,)\s*(?:[sS]?\d+(?:\.\d+)*[A-Za-z]?|\(?[a-z]\)?)(?=\W|$)", re.I)


def literal(text, value):
    return bool(re.search(r"(?<![a-z0-9_])"+re.escape(" ".join(value.split()))+r"(?![a-z0-9_])",
                          " ".join(text.split()),re.I))


def sites(text):
    """Conservative location hints only. / 只识别常见编号和段名。"""
    out = set()
    for m in TARGET.finditer(text):
        name = m[1].lower()
        kind = {"fig":"figure", "sec":"section", "eq":"equation"}.get(name,name)
        code = m[2].lower().replace("(","").replace(")","")
        if code.isalpha() and kind not in ("panel","appendix","supplement"):
            continue
        out.add((kind,code))
    return out


def named_places(text):
    result = sites(text)
    for m in NAMES.finditer(text):
        key=m[0].lower()
        if key in ("appendix","supplement") and any(k==key for k,v in result):
            continue
        # A single figure caption is one location.
        if (key in ("caption","legend") and any(k in ("figure","panel") for k,v in result)
                and not re.search(r"\b(?:and|including|plus|along with)\s+(?:(?:its|the|their|a) )?$",text[:m.start()],re.I)):
            continue
        result.add(("part",key))
    return result


def plural_sites(text):
    return bool(PLURAL_SITE.search(text) or len(named_places(text))>1 or
                any(ID_LIST.match(text, m.end()) for m in TARGET.finditer(text)))


def split_statements(text):
    return [s.strip() for s in BOUNDARY.split(text) if s.strip()]


def enclosing(text, selected):
    """Keep context within a sentence. Never cut decimals or use a new sentence to qualify it."""
    if text==selected:
        return "", ""
    start=text.index(selected)
    end=start+len(selected)
    left,right=0,len(text)
    for match in BOUNDARY.finditer(text):
        if match.end()<=start:
            left=match.end()
        if match.start()>=end:
            right=match.start()
            break
    return text[left:start],text[end:right]


def clipped(text, selected):
    before,after=enclosing(text,selected)
    edge = before+" "+after
    if (NEGATIVE.search(edge) or CONDITION.search(edge) or LIMITS["uncertainty"].search(edge) or
            LIMITS["reporting"].search(edge) or LIMITS["planned"].search(edge) or
            WINDOW.search(edge) or LIMITS["approximation"].search(edge)):
        return True
    if re.match(r"[\d.]",selected) and re.search(r"[+\-−<=>~≤≥±≈]\s*$",before):
        return True
    if selected[-1].isdigit() and re.match(r"\s*(?:[%‰°]|(?:kg|km|ms|mm|cm|s|h|ml|mg|m)\b)",after,re.I):
        return True
    return bool(re.match(r"\s*[,()]?\s*(?:although|but|whereas|rather than|except|subject to|"
                         r"provided that|for (?:those|the subset)|in (?:the )?subgroup)\b",after,re.I))


def test_attachment(claim,source):
    """A descriptive share next to a test may be a different outcome."""
    if not TEST.search(claim):
        return False
    def paired(text):
        # Semicolon-separated results are separate, as are explicit independent contrasts.
        return any(TEST.search(row) and PERCENT.search(row) for row in
                   re.split(r";|[。!?]|\.(?=\s+[A-Z])|\b(?:whereas|while|but)\b",text))
    return not TEST.search(source) or (paired(claim) and not paired(source))


def allocation(text):
    """Detect value/entity reassignment even with filler words or a new sentence order."""
    contexts={}
    repeats=set()
    for row in re.split(r";|[。!?]|\.(?=\s+[A-Z])|\b(?:and|but|while|whereas|versus|vs)\b",LOCATOR.sub(" ",text),flags=re.I):
        values=quantities(row)
        if len(values)!=1:
            continue
        key=next(iter(values))
        if key in contexts:
            repeats.add(key)
        contexts[key]={t for t in words(row) if not (GROUP.fullmatch(t) or EXPLANATORY.fullmatch(t))}
    return {k:v for k,v in contexts.items() if k not in repeats and v}


def swapped_numbers(claim, source):
    if len(quantities(claim))<2:
        return False
    a,b=allocation(claim),allocation(source)
    shared=a.keys() & b.keys()
    if not 2<=len(shared)<=16:
        return False
    for k in shared:
        for v in shared-{k}:
            if ((a[k]-a[v]) & (b[v]-b[k]) and (a[v]-a[k]) & (b[k]-b[v])):
                return True
    return False


SHIFT = cue(r"no longer|previously (?:claimed|assumed|concluded|treated|implied|required)|"
            r"(?:removed|withdrew|retracted|softened|weakened|tempered|dropped) (?:the |our |an? )?"
            r"(?:earlier |previous |original |strong |causal |definitive )*(?:claim|conclusion|interpretation|assumption|assertion|statement)s?|"
            r"rather than (?:claiming|assuming|concluding|requiring)")
CAUTIOUS = cue(r"consistent with|compatible with|cannot distinguish|candidate|alternative|"
               r"might|possible|suggests?|provisionally|one interpretation|could|potential|plausible|if|may")
AGREEMENT = cue(r"(?:are|is|were|was|remain|remains|be|confirmed|found) (?:fully |in )?"
                r"(?:consistent|compatible|agreement|equivalent|aligned)|(?:agrees?|agreed|accords?) with|"
                r"confirm(?:s|ed)? (?:the )?(?:agreement|compatibility|consistency)")
PENDING_TEST = cue(r"untested|unresolved|pending|unknown whether|unclear whether|"
                   r"(?:to be|remain\w* to be|must be|should be|not (?:yet )?(?:been )?) ?"
                   r"(?:compared|assessed|checked|verified|tested|established|determined|confirmed)|"
                   r"would (?:require|need)|cannot (?:assess|determine|confirm|verify|establish|compare)")
INTERVAL = re.compile(r"\b(displayed|plotted|shown|illustrated|visible|observed|measured|"
                      r"simulated|simulation|sampling|recording|training|evaluation|analysis|study|"
                      r"acquisition|operating|follow[- ]up|enrol+ment|monitoring|collection)"
                      r" (?:time[- ]?)?(?:window|interval|period|range|duration|span|phase|times?)s?\b", re.I)
WINDOW_KIND = {"displayed":"display","plotted":"display","shown":"display","illustrated":"display",
               "visible":"display","simulation":"simulation","simulated":"simulation"}
OBJECT_ID = re.compile(r"(?<![\w-])(?:[A-Za-z]{1,8}[-_]?\d{1,5}[A-Za-z]?|"
                       r"(?:site|cohort|group|sample|arm|device|model|station|location|route|trial) "
                       r"(?:\d{1,5}|[A-Z](?!\w)))(?![\w-])", re.I)
SEPARATE = re.compile(r"[;。!?]|\.(?=\s+[A-Z])|\b(?:whereas|while|but|and|versus)\b", re.I)


def object_ids(text):
    return {v.casefold() for v in OBJECT_ID.findall(LOCATOR.sub(" ", text))}


def local_bindings(text):
    """One explicit subject per independent part. Never infer an owner across a list.
    对单一明确对象核对同一分句中的事实。并列列表需人工判断。
    """
    rows = {}
    repeated = set()
    for part in SEPARATE.split(text):
        owners = object_ids(part)
        if len(owners) != 1:
            continue
        key = next(iter(owners))
        if key in rows:
            repeated.add(key)
        content = OBJECT_ID.sub(" ", LOCATOR.sub(" ", part))
        tags = {("amount", n) for n in quantities(content)}
        tags.update(("direction", d) for d in directions(content))
        tags.update(("measure", t) for t in measures(content))
        tags.update(("limit", k) for k,p in LIMITS.items() if p.search(content))
        if NEGATIVE.search(content):
            tags.add(("limit","negative"))
        rows[key] = tags
    return {k:v for k,v in rows.items() if k not in repeated}


PLACE_WORD = cue(r"abstract|introduction|methods|results|discussion|conclusions?|appendix|supplement|"
                 r"captions?|legends?|proofs?|tables?|figures?|panels?|plots?|diagrams?|manuscript")
POINTS_BACK = cue(r"(?:those|these|the same|both|all these) (?:values|results|estimates|counts|"
                  r"numbers|figures|rates|percentages|conclusions|changes|data|comparisons)")
QUALIFIED_UNIT = cue(r"unique|distinct|per (?:\w+ )?(?:person|record|unit|sample|event|site|"
                     r"participant|year|day|subject|observer|visit|entry)|counted once|once per|"
                     r"at least one|one per|after deduplication|without duplicates")
RANK_WORD = cue(r"highest|lowest|most|fewest|largest|smallest|leads?|led|ranks?|ranked|"
                r"more (?:\w+ )?(?:events|observations|samples|units|records|entries|counts)")


RECONSTRUCTION = cue(r"reconstruct\w*|infer(?:red|ence|ring)?|back[- ]?calculat\w*|"
                     r"numerically consistent with|matches? (?:the )?(?:rounded|reported|displayed)|"
                     r"reproduc\w* (?:the )?(?:rounded|reported|displayed)|"
                     r"(?:can|could) be (?:obtained|calculated|recovered|derived) from")
DEFINITION = cue(r"(?:was|were|is|are) (?:defined|computed|calculated|coded|operationali[sz]ed) (?:as|by|using)|"
                 r"we (?:used|defined|computed|calculated|coded)|(?:the )?(?:study|authors?) (?:used|defined)|"
                 r"means|denotes|represents|refers to|is the (?:proportion|ratio|percentage|fraction|share) of")
DOCUMENTED_ZERO = cue(r"(?:record\w*|cod(?:e[sd]?|ing)|enter(?:ed)?|list(?:ed|s)?|report(?:ed|s)?)"
                      r"(?:\s+\w+){0,4}\s+(?:zero|0|none|no)|(?:zero|0) (?:recorded|reported|coded|entries|records)")
LITERAL_ABSENCE = cue(r"(?:there (?:were|was|are|is)|had|contained|have|has) (?:no|zero|0)|"
                      r"none (?:were|was|occurred)|no \w+(?: \w+)? (?:occurred|existed|were present)|"
                      r"(?:was|were) absent")
PURPOSE = cue(r"(?:intended|designed|chosen|selected|used|aims?|aimed|seeks?|sought) to|"
              r"(?:aim|purpose|intention|objective) (?:is|was) to|in order to")
OUTCOME_VERB = cue(r"reduc(?:ed|es)|increas(?:ed|es)|decreas(?:ed|es)|improv(?:ed|es)|"
                   r"prevent(?:ed|s)|avoid(?:ed|s)|eliminat(?:ed|es)|shorten(?:ed|s)|ensur(?:ed|es)")


def basis_risks(claim, source):
    """Keep a calculation, a record and a design aim within their own scope.
    提示复算、记录和设计目的可能被扩大解释的句子。
    """
    if claim.casefold() == source.casefold():
        return []
    risks = []
    if (RECONSTRUCTION.search(source) and DEFINITION.search(claim)
            and not (RECONSTRUCTION.search(claim) or LIMITS["uncertainty"].search(claim)
                     or LIMITS["planned"].search(claim) or NEGATIVE.search(claim))):
        risks.append("verify_original_definition")
    if (DOCUMENTED_ZERO.search(source) and LITERAL_ABSENCE.search(claim)
            and not (DOCUMENTED_ZERO.search(claim) or DETECTION.search(claim)
                     or LIMITS["uncertainty"].search(claim))):
        risks.append("recorded_zero_vs_absence")
    if (PURPOSE.search(source) and OUTCOME_VERB.search(claim)
            and not (PURPOSE.search(claim) or LIMITS["uncertainty"].search(claim)
                     or NEGATIVE.search(claim))):
        risks.append("verify_effect_beyond_aim")
    return risks


def delivery_risks(assertion, claim, source):
    """A figure computed from displayed inputs need not be printed at the cited site.
    可由给定数值算出不等于在指定位置印出了这个数值。
    """
    risks = []
    if PLACE_WORD.search(assertion) or sites(assertion) or re.search(r"§\s*\d",assertion):
        def values(t):
            t = re.sub(r"§{1,2}\s*\d+(?:\.\d+)*", " ", t)
            return {n for sign,n,unit in quantities(t)}
        if values(claim) - values(source):
            risks.append("confirm_value_at_named_site")
        if POINTS_BACK.search(assertion):
            risks.append("resolve_referenced_items")
    if RANK_WORD.search(claim) and QUALIFIED_UNIT.search(source) and not QUALIFIED_UNIT.search(claim):
        risks.append("confirm_ranking_unit")
    return risks


def scope_risks(claim, source):
    risks = []
    if object_ids(claim) - object_ids(source):
        risks.append("check_object_identifier")
    a, b = local_bindings(claim), local_bindings(source)
    if len(b)>1:
        other = Counter(t for facts in b.values() for t in facts)
        if any(any(other[t] for t in a[k]-b[k]) for k in a.keys() & b.keys()):
            risks.append("check_object_fact_pair")
    def windows(s):
        return {WINDOW_KIND.get(w,w) for w in INTERVAL.findall(s.lower())}
    if windows(claim) - windows(source):
        risks.append("confirm_interval_basis")
    if (AGREEMENT.search(claim) and not (NEGATIVE.search(claim) or PENDING_TEST.search(claim))
            and (not AGREEMENT.search(source) or NEGATIVE.search(source) or PENDING_TEST.search(source))):
        risks.append("agreement_needs_evidence")
    return risks


def transition(assertion, prior, current):
    """Flag a retrospective assertion even if the revised wording is accurate."""
    if not SHIFT.search(assertion):
        return []
    cues = ["check_original_position"]
    if prior is None:
        cues.append("original_position_unprovided")
    else:
        if CAUTIOUS.search(prior) or NEGATIVE.search(prior):
            cues.append("original_already_qualified")
        if prior == current:
            cues.append("same_passage_before_after")
    return cues


def link(claim, source, reply, live, selected, has_prior, preview, prior=None):
    """Rank risks in a specific pairing, with a separate queue for mapping work."""
    risks, mapping = [], []
    left,right = split_statements(claim),split_statements(source)
    if len(left)>1 or len(right)>1:
        mapping.append("select_one_statement")
    if selected and (clipped(live,source) or clipped(reply,claim)):
        risks.append("read_omitted_condition")
    before,after=enclosing(reply,claim) if selected else ("","")
    assertion=before+claim+after
    risks.extend(transition(assertion,prior,source))
    risks.extend(scope_risks(claim,source))
    risks.extend(basis_risks(claim,source))
    risks.extend(delivery_risks(assertion,claim,source))
    if selected and (object_ids(assertion)-object_ids(claim) or
                     object_ids(" ".join(enclosing(live,source)))-object_ids(source)):
        mapping.append("include_subject_in_selection")
    if preview:
        mapping.append("confirm_rendered_copy")
    if WORK.search(assertion) and not has_prior:
        mapping.append("need_prior_or_confirmation")
    if plural_sites(assertion):
        mapping.append("split_destinations")
    if WHY.search(assertion) and not REASON.search(source) and not WHY.search(source) and not NEGATIVE.search(assertion):
        risks.append("reason_not_shown_here")
    if DID.search(assertion) and not DID.search(source) and not NEGATIVE.search(assertion):
        risks.append("operation_needs_record")
    if (NULL.search(claim) and not DETECTION.search(claim) and DETECTION.search(source)
            and (NEGATIVE.search(source) or re.search(r"\b(?:non[- ]?significant|undetectable)\b",source,re.I))):
        risks.append("absence_vs_nondetection")
    if test_attachment(assertion,source):
        risks.append("identify_tested_outcome")
    if swapped_numbers(claim,source):
        risks.append("check_value_owner")
    if ARTWORK.search(assertion) and CAPTION.search(source) and not ARTWORK.search(source):
        risks.append("caption_is_not_panel")
    if len(left)==len(right)==1:
        special={"uncertainty_missing","scope_missing","approximation_missing","reporting_missing",
                 "planned_missing","negation_changed","cause_needs_source","universal_needs_source",
                 "strength_needs_source","intent_needs_source","check_quantity_or_measurement",
                 "direction_needs_source","possible_role_reversal","check_qualifier_target",
                 "check_window","check_sequence","check_number_unit_or_bound","check_predicate_target",
                 "check_assignment_or_scope","check_definitive_label"}
        for key in compare(claim,source)["priority"]:
            if key in special:
                risks.append(key)
    return dict(cues=risks, mapping=mapping, selected_pair=selected, manual_review_required=True)

