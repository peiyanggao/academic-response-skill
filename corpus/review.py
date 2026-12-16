"""Source checks and tentative links for the review queue. / 证据检查和待核对的配对线索。"""
import hashlib
import re
from collections import defaultdict

from .disciplines import fields
from .extract import PARSER, POINT, REPLY, LOW
from .leads import leads
from .store import atomic, compact, doi, encode, safe

DOI_TEXT = re.compile(r"\b10\.\d{4,9}/[-a-z0-9._;/()]+", re.I)
TOKEN = re.compile(r"[a-z0-9]{4,}")
STOP = {"this", "from", "with", "that", "these", "their", "when", "into", "have", "been", "were",
        "also", "they", "article", "reviewer", "peer", "there", "more", "than", "such", "would", "which"}


def identity(record, text):
    """Screen the first page. An absence is inconclusive. / 仅核查首页，没有匹配时保留未知。"""
    key, role = record["doi"], record["role"]
    body = text.lower().replace("\xad", "")
    refs = []
    for match in DOI_TEXT.finditer(body):
        try:
            refs.append(doi(match.group()))
        except ValueError:
            pass
    title = compact(record["title"])
    if key in refs:
        return "doi_match"
    if len(title) >= 12 and title in compact(body):
        return "title_match"
    if role == "publication" and refs:
        return "other_doi"
    if role == "peer_review":
        words = set(TOKEN.findall(record["title"].lower())) - STOP
        if len(words) >= 4 and len(words & set(TOKEN.findall(body[:1500]))) / len(words) >= .65:
            return "similar_title"
    return "unconfirmed"


def checks(db):
    for row in db.execute("""SELECT a.doi,a.role,a.sha256,p.title,p.code,t.text,
                      (SELECT count(*) FROM pages l WHERE l.sha256=a.sha256 AND l.chars<?) AS low,
                      (SELECT count(*) FROM segments s WHERE s.sha256=a.sha256 AND s.section='reviewer') AS reports
                    FROM active_docs a JOIN papers p USING(doi) JOIN extracted x USING(sha256)
                    JOIN pages t USING(sha256) WHERE t.page=1 AND x.extractor=?
                    AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=a.sha256)
                    ORDER BY a.doi,a.role,a.sha256""", (LOW, PARSER)):
        yield {"doi": row["doi"], "code": row["code"], "role": row["role"], "sha256": row["sha256"],
               "identity": identity(row, row["text"]), "low_pages": row["low"],
               "reviewer_heading": bool(row["reports"])}


def round_key(name):
    value = name.strip().lower().rstrip(":")
    return "initial" if value in ("initial version", "initial comments") else value


def location(segment):
    return {k: segment[k] for k in ("role", "sha256", "seq", "seq_end", "page", "end_page", "stop", "speaker", "round", "point", "section")}


def pairs(db, key):
    """Suggest links only for unambiguous numbered comments or immediately adjacent replies.
    只为唯一同编号或紧邻的显式答复提出候选。任何候选都不能直接计入结论。
    """
    rows = db.execute("""SELECT s.*,coalesce((SELECT min(d.round) FROM documents d WHERE d.doi=s.doi
                         AND d.sha256=s.sha256 AND d.status='ok' AND d.round!=''),'') AS file_round
                     FROM active_segments s JOIN extracted x USING(sha256)
                     WHERE s.doi=? AND x.extractor=? AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=s.sha256)
                     ORDER BY s.sha256,s.seq""", (key, PARSER))
    requests, replies = defaultdict(list), defaultdict(list)
    prior = None
    for row in rows:
        r = dict(row)
        r["round"] = r["round"] or r["file_round"]
        token = (r["speaker"], round_key(r["round"]), r["point"])
        start = r["text"].strip().splitlines()[0]
        if (prior and prior["sha256"] == r["sha256"] and prior["seq_end"]+1 == r["seq"]
                and prior["section"] == r["section"] and prior["point"] == r["point"]
                and prior["speaker"] == r["speaker"] and r["page"] > prior["page"]
                and r["section"] in ("quoted_point", "quoted_reviewer", "reviewer", "editor", "quoted_editor")
                and not POINT.match(start) and not re.match(r"(?i)^(?:reviewer|referee|editor)\b", start)):
            prior["seq_end"] = r["seq"]
            prior["end_page"] = r["page"]
            prior["stop"] = r["stop"]
            continue
        r["seq_end"], r["end_page"] = r["seq"], r["page"]
        if r["section"] == "reply" and REPLY.match(start):
            if prior and prior["sha256"] == r["sha256"] and prior["seq_end"]+1 == r["seq"] and prior["speaker"] and (
                prior["section"] in ("quoted_point", "reviewer", "quoted_reviewer", "quoted_editor", "editor")
                and prior["speaker"] == r["speaker"] and prior["point"] == r["point"]
            ):
                yield {"doi": key, "state": "candidate", "basis": "adjacent", "request": location(prior),
                       "reply": location(r)}
            if all(token):
                replies[token].append(location(r))
        if r["section"] in ("reviewer", "editor") and all(token) and POINT.match(start):
            requests[token].append(r)
        prior = r
    for token in sorted(requests.keys() & replies.keys()):
        if len(requests[token]) == len(replies[token]) == 1:
            ask, reply = location(requests[token][0]), replies[token][0]
            if ask["sha256"] != reply["sha256"] or ask["seq_end"]+1 != reply["seq"]:
                yield {"doi": key, "state": "candidate", "basis": "speaker_round_point",
                       "request": ask, "reply": reply}


def packet(lib, key, *, include_text=False):
    db = lib.db
    key = doi(key)
    p = db.execute("SELECT * FROM papers WHERE doi=? AND cohort='development' AND blocked=0", (key,)).fetchone()
    if p is None:
        raise ValueError("Outside active development / 非可用开发材料")
    sources = []
    for d in db.execute("""SELECT a.role,a.sha256,a.pages,x.extractor FROM active_docs a
                            LEFT JOIN extracted x USING(sha256)
                            WHERE a.doi=? AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=a.sha256)
                            ORDER BY a.role,a.sha256""", (key,)):
        if d["extractor"] != PARSER:
            continue
        doc = dict(d)
        doc["sources"] = [dict(r) for r in db.execute("""SELECT origin,path,source,version,round FROM documents
                                WHERE doi=? AND sha256=? AND status='ok' ORDER BY origin,path""", (key, d["sha256"]))]
        first = db.execute("SELECT text FROM pages WHERE sha256=? AND page=1", (d["sha256"],)).fetchone()
        doc["identity"] = identity(dict(p, role=d["role"]), first[0])
        doc["low_text"] = [r[0] for r in db.execute("SELECT page FROM pages WHERE sha256=? AND chars<? ORDER BY page",
                                                    (d["sha256"], LOW))]
        if include_text:
            doc["content"] = [dict(r) for r in db.execute("SELECT page,text FROM pages WHERE sha256=? ORDER BY page", (d["sha256"],))]
        doc["markers"] = [dict(r) for r in db.execute("""SELECT seq,page,stop-length(text) AS start,stop,speaker,
                                                    round,point,section FROM segments WHERE sha256=? ORDER BY seq""",
                                                    (d["sha256"],))]
        sources.append(doc)
    if not sources:
        raise ValueError("No extracted files / 没有可用的提取结果")
    return {**fields(db, key)[key], "doi": key, "title": p["title"], "journal": p["journal"], "article_type": p["article_type"],
            "study": p["study"], "state": "needs_review", "files": sources, "pairs": list(pairs(db, key)),
            "echoes": list(echoes(db, key)), "leads": list(leads(db, key)),
            "existing_ids": [r[0] for r in db.execute("SELECT id FROM issues WHERE doi=? ORDER BY id", (key,))]}


def batch(lib, limit, after="", include_text=False, include_reviewed=False):
    """Export a stable DOI interval, one paper at a time. / 按 DOI 顺序逐篇导出一批待复核材料。"""
    if not 1 <= limit <= 500:
        raise ValueError("Use 1–500 papers / 请选择 1 至 500 篇")
    after = doi(after) if after else ""
    query = """SELECT DISTINCT a.doi FROM active_docs a
               WHERE a.role IN ('peer_review','decision_letter') AND a.doi>?
               AND (? OR NOT EXISTS (SELECT 1 FROM current_issues i WHERE i.doi=a.doi))
               AND NOT EXISTS (
                 SELECT 1 FROM documents b LEFT JOIN extracted x USING(sha256)
                 LEFT JOIN failures f USING(sha256) WHERE b.doi=a.doi AND b.status='ok'
                 AND (x.sha256 IS NULL OR x.extractor!=? OR f.sha256 IS NOT NULL))
               ORDER BY a.doi LIMIT ?"""
    keys = [r[0] for r in lib.db.execute(query, (after, include_reviewed, PARSER, limit+1))]
    if not keys:
        return {"count": 0}
    selected = keys[:limit]
    label = hashlib.sha256(encode([selected, include_text]).encode()).hexdigest()[:20]
    path = safe(lib.work, "packets/batch-" + label + ".jsonl")
    with atomic(path) as stream:
        for key in selected:
            stream.write(encode(packet(lib, key, include_text=include_text)) + "\n")
    return {"count": len(selected), "path": str(path), "last_doi": selected[-1], "more": len(keys) > limit}


def echoes(db, key, width=16):
    """Locate an unambiguous repeated passage in a response section.
    在答复区中找原审稿段落的复述，仅供定位，不推断答复内容。
    """
    sources, quotes = [], []
    query = """SELECT s.*,stop-length(s.text) AS start FROM active_segments s
               JOIN extracted x USING(sha256) WHERE s.doi=? AND x.extractor=?
               AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=s.sha256)
               AND s.section IN ('reviewer','editor','quoted_reviewer','quoted_point','quoted_editor')
               AND s.speaker!='' ORDER BY s.sha256,s.seq"""
    for row in db.execute(query, (key, PARSER)):
        spans = [(m[0].lower(), m.start(), m.end()) for m in re.finditer(r"[^\W_]+", row["text"])]
        if len(spans) < width:
            continue
        target = quotes if row["section"].startswith("quoted_") else sources
        target.append((row, spans))
    if not sources or not quotes:
        return
    index = {}
    for sid, (source, spans) in enumerate(sources):
        words = tuple(t[0] for t in spans)
        for start in range(len(spans) - width + 1):
            token = (source["speaker"], words[start:start+width])
            index[token] = None if token in index else (sid, start)

    def where(row, words, start, size):
        return {**{field: row[field] for field in ("role", "sha256", "seq", "page", "speaker", "round", "point")},
                "start": row["start"] + words[start][1], "stop": row["start"] + words[start+size-1][2]}

    for quote, spans in quotes:
        words = tuple(t[0] for t in spans)
        best = {}
        pos = 0
        while pos + width <= len(words):
            found = index.get((quote["speaker"], words[pos:pos+width]))
            if found is None:
                pos += 1
                continue
            sid, start = found
            source, original = sources[sid]
            size = width
            while (start+size < len(original) and pos+size < len(words)
                   and original[start+size][0] == words[pos+size]):
                size += 1
            if (source["sha256"] != quote["sha256"] or source["seq"] < quote["seq"]) and (
                    not (source["point"] and quote["point"]) or source["point"] == quote["point"]):
                if sid not in best or size > best[sid][0]:
                    best[sid] = (size, start, pos)
            pos += size
        for sid, (size, start, pos) in best.items():
            source, original = sources[sid]
            yield {"doi": key, "state": "repeated_passage", "length_words": size,
                   "request": where(source, original, start, size), "quote": where(quote, spans, pos, size)}
