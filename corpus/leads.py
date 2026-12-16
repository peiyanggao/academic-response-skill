"""Conservative term-based navigation through original reports. / 在审稿原件中按关键词找精读线索。"""
import re
from collections import Counter, defaultdict

from .extract import PARSER
from .store import atomic, encode

# A tag is a search aid. A sentence can support several readings.
# 标签只用来检索。同一句话可能有多种解读。
CUES = (
    ("A", "definition", "定义、终点与标签", r"(?:operational|clinical|outcome) definitions?|define[ds]?|"
     r"(?:composite|primary|secondary) (?:end[ -]?points?|outcomes?)|reference standards?|ground truth|labell?ing|measurement error"),
    ("B", "comparison", "对照与比较条件", r"(?:control|comparison|reference) (?:groups?|arms?|conditions?)|"
     r"comparators?|benchmark(?:ing|s)?|head[ -]to[ -]head|fair comparisons?|compared? (?:with|to|against)|same data[ -]?sets?"),
    ("C", "power", "样本量、效能或估计精度", r"sample sizes?|statistical power|under[ -]?powered|power (?:analysis|calculations?)|"
     r"numbers? of (?:participants|events|subjects|patients)|confidence intervals?|credible intervals?|precision|uncertainty|denominators?"),
    ("C", "inference", "统计推断与敏感性分析", r"multiple (?:testing|comparisons?)|p[ -]?values?|"
     r"(?:sensitivity|subgroup|stratified) analys(?:is|es)|effect sizes?|interaction (?:terms?|tests?)|statistical significance"),
    ("D", "scope", "外部验证与适用范围", r"generaliz(?:e|ability|ation)|generalis(?:e|ability|ation)|"
     r"external (?:data[ -]?sets?|validat\w*|cohorts?)|independent (?:validation|cohorts?)|transportability|out[ -]of[ -]sample"),
    ("E", "bias", "混杂、偏倚与选择", r"confound(?:ing|ers?)|(?:residual|selection|survivor|attrition|immortal time) bias|"
     r"unmeasured factors?|reverse causation|missing data|drop[ -]?outs?|loss to follow[ -]?up|adjust(?:ed|ment)? for"),
    ("F", "claims", "主张、限定与解释", r"overstat\w*|overinterpret\w*|tone down|temper(?:ed)?|"
     r"(?:causal|strong|broad|unsupported) (?:claims?|conclusions?|language|statements?)|not supported|cannot conclude|more cautious"),
    ("G", "documentation", "复现与数据说明", r"source code|code (?:availability|repository)|data (?:availability|sharing)|"
     r"reproducib\w*|replicab\w*|documentation|raw data|analysis scripts?|source data|github"),
    ("G", "presentation", "图表与呈现", r"(?:figure|table) (?:captions?|legends?|notes?)|axis labels?|"
     r"error bars?|scale bars?|main (?:text|figures?)|supplementary (?:tables?|figures?)"),
)
PATTERNS = [(t, cue, label, re.compile(r"\b(?:" + pat + r")\b", re.I)) for t, cue, label, pat in CUES]
REQUEST = re.compile(r"\b(?:please|could (?:the )?(?:authors|you)|should|would like|suggest|recommend|"
                     r"unclear|concern|clarify|necessary|required|why|whether)\b|[?？]", re.I)


def leads(db, doi=None):
    query = """SELECT s.doi,p.journal,p.article_type,p.code,s.sha256,s.seq,s.speaker,s.round,s.point,s.page,
                      s.stop-length(s.text) AS start,s.text FROM active_segments s JOIN papers p USING(doi)
               JOIN extracted x USING(sha256) WHERE s.section IN ('editor','reviewer')
               AND x.extractor=? AND NOT EXISTS (SELECT 1 FROM failures f WHERE f.sha256=s.sha256)"""
    args = [PARSER]
    if doi:
        query += " AND s.doi=?"
        args.append(doi)
    query += " ORDER BY s.doi,s.sha256,s.seq"
    for row in db.execute(query, args):
        content = row["text"]
        for topic, cue, label, rule in PATTERNS:
            match = rule.search(content)
            if not match:
                continue
            start = row["start"] + match.start()
            window = content[max(0, match.start()-180):match.end()+180]
            result = {field: row[field] for field in row.keys() if field not in ("text", "start")}
            result.update(state="needs_review", topic_hint=topic, cue=cue, label=label,
                          has_request_cue=bool(REQUEST.search(window)), start=start,
                          stop=row["start"]+match.end(), term=match[0])
            yield result


def write_leads(db, out, csvfile):
    papers, by_cue, groups = set(), defaultdict(set), Counter()
    columns = ["doi", "code", "journal", "article_type", "topic_hint", "label", "term", "speaker",
               "round", "point", "page", "seq", "start", "stop", "sha256", "has_request_cue", "state"]

    def rows():
        with atomic(out / "leads.jsonl") as stream:
            for item in leads(db):
                papers.add(item["doi"])
                groups[item["cue"]] += 1
                by_cue[item["cue"]].add(item["doi"])
                stream.write(encode(item) + "\n")
                yield [item[k] for k in columns]
    csvfile(out / "leads.csv", columns, rows())
    return {"papers": len(papers), "matches": sum(groups.values()),
            "cues": {cue: {"label": label, "papers": len(by_cue[cue]), "matches": groups[cue]}
                     for _, cue, label, _ in PATTERNS}}
