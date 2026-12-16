"""Validated, variable-length issue histories. / 可追溯、轮数不限的争议记录。"""
import json
import re
from collections import Counter
from pathlib import Path

from .extract import PARSER
from .store import compact, doi, encode, sha
from .review import identity as check_identity

ASSESSMENTS = {"followup", "specific", "general", "related", "cross_reviewer"}
EVIDENCE = {
    "comment": {"peer_review", "decision_letter"},
    "response": {"peer_review", "author_response"},
    "feedback": {"peer_review", "decision_letter"},
    "publication": {"publication"},
}
VIEWS = """
CREATE TABLE IF NOT EXISTS previous_issues(
 doi TEXT,id TEXT,payload TEXT,PRIMARY KEY(doi,id,payload)
);
CREATE VIEW IF NOT EXISTS current_issues AS
 SELECT i.* FROM issues i JOIN papers p USING(doi)
 WHERE p.cohort='development' AND p.blocked=0
 AND NOT EXISTS (
    SELECT 1 FROM events e WHERE e.doi=i.doi AND e.id=i.id
    AND NOT EXISTS (SELECT 1 FROM documents a JOIN extracted x USING(sha256)
                    WHERE a.doi=e.doi AND a.role=e.role AND a.sha256=e.sha256 AND a.status='ok' AND x.extractor='{parser}'
                    AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=x.sha256))
 );
CREATE VIEW IF NOT EXISTS current_events AS
 SELECT e.* FROM current_issues i JOIN events e USING(doi,id);
"""


def prepare(lib):
    old = lib.db.execute("SELECT sql FROM sqlite_master WHERE name='current_issues'").fetchone()
    if old and (f"x.extractor='{PARSER}'" not in old[0] or "FROM active_docs" in old[0]):
        lib.db.executescript("DROP VIEW IF EXISTS current_events; DROP VIEW IF EXISTS current_issues;")
    lib.db.executescript(VIEWS.format(parser=PARSER))


def need(condition, text):
    if not condition:
        raise ValueError(text)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def source_event(paper, ref, kind, speaker, assessment="", revision="", role="peer_review"):
    return {"kind": kind, "speaker": speaker, "round": revision, "assessment": assessment, "role": role,
            "sha256": paper["sources"][role]["sha256"], "pages": ref["pages"], "phrase": ref["phrase"],
            "summary": ref.get("text", ""), "summary_en": ref.get("text_en", ""), "partial": bool(ref.get("partial"))}


def legacy(book):
    for paper in book["papers"]:
        for q in paper["issues"]:
            speaker = q["speaker"]
            events = [source_event(paper, q["comment"], "comment", speaker, revision=q["round"]),
                      source_event(paper, q["response"], "response", "author")]
            fb = q["feedback"]
            if fb:
                events.append(source_event(paper, fb, "feedback", fb["speaker"], q["feedback_type"]))
                if "reply" in fb:
                    events.append(source_event(paper, fb["reply"], "response", "author"))
                if "last" in fb:
                    last = fb["last"]
                    events.append(source_event(paper, last, "feedback", last.get("speaker", fb["speaker"]), last["type"]))
            pub = q["publication"]
            if pub:
                events.append(source_event(paper, pub, "publication", "paper", role="publication"))
                if "also" in pub:
                    events.append(source_event(paper, pub["also"], "publication", "paper", role="publication"))
            payload = {k: v for k, v in q.items() if k not in ("comment", "response", "publication", "feedback", "feedback_type")}
            yield dict(payload, doi=paper["doi"], events=events, reviewed=True, source="knowledge")


def validate(lib, obj, checked=None):
    need(isinstance(obj, dict), "Expected an issue object / 每行应为一条争议")
    key = doi(obj.get("doi"))
    identity = obj.get("id")
    need(isinstance(identity, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", identity), "Invalid issue ID / 争议编号无效")
    paper = lib.db.execute("SELECT * FROM papers WHERE doi=?", (key,)).fetchone()
    need(paper and paper["cohort"] == "development" and not paper["blocked"], "Outside active development / 非可用开发材料")
    need(obj.get("reviewed") is True, "Review required / 待核实")
    need(obj.get("topic") in tuple("ABCDEFG"), "Invalid topic / 主题无效")
    for field in ("title", "claim", "possible_concern", "first_check", "remaining"):
        need(nonempty(obj.get(field)), "Missing field / 缺少字段 " + field)
    strategies = obj.get("strategies")
    need(isinstance(strategies, list) and all(map(nonempty, strategies)), "Invalid strategies / 策略格式无效")
    chain = obj.get("events")
    need(isinstance(chain, list) and len(chain) > 0, "Missing evidence / 缺少证据")
    speaker, prev, feedback, records = "", "", [], []
    for seq, e in enumerate(chain, 1):
        need(isinstance(e, dict), "Invalid event / 事件格式无效")
        kind, actor, rating = e.get("kind"), e.get("speaker"), e.get("assessment", "")
        role, digest = e.get("role"), e.get("sha256")
        need(kind in EVIDENCE and role in EVIDENCE[kind], "Wrong file role / 文件用途不匹配")
        need(isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest), "Invalid digest / 校验值无效")
        need(nonempty(actor) and actor == actor.strip(), "Missing speaker / 缺少发言人")
        if role == "decision_letter":
            need(actor.lower() in ("editor", "编辑"), "Decision letter needs an editor / 编辑决定应标明编辑身份")
        need(isinstance(e.get("round", ""), str), "Invalid round / 轮次格式无效")
        if seq == 1:
            need(kind == "comment" and actor not in ("author", "paper"), "Start with the request / 首条应为意见")
            speaker = actor
        elif kind == "comment":
            raise ValueError("Separate the requests / 不同请求需要拆分")
        elif kind == "response":
            need(prev in ("comment", "feedback") and actor == "author", "Unexpected response / 回复顺序或身份不符")
        elif kind == "feedback":
            need(prev == "response" and rating in ASSESSMENTS, "Invalid feedback / 反馈顺序或分类不符")
            need((speaker != actor) == (rating == "cross_reviewer") and actor not in ("author", "paper"),
                 "Reviewer mismatch / 反馈发言人不符")
            feedback.append(rating)
        elif kind == "publication":
            need(actor == "paper", "Publication is a separate check / 发表版单独核查")
        if kind != "feedback":
            need(not rating, "Only feedback has an assessment / 仅反馈可评价")
        if prev == "publication":
            need(kind == "publication", "Keep publication checks last / 发表版核对放在最后")
        prev = kind
        pagenos = str(e.get("pages", ""))
        need(re.fullmatch(r"[1-9]\d{0,5}(?:-[1-9]\d{0,5})?", pagenos), "Invalid pages / 页码格式无效")
        pages = list(map(int, pagenos.split("-")))
        a, b = pages[0], pages[-1]
        doc = lib.db.execute("""SELECT a.pages FROM active_docs a JOIN extracted x USING(sha256)
                                WHERE a.doi=? AND a.role=? AND a.sha256=? AND x.extractor=?
                                AND NOT EXISTS (SELECT 1 FROM failures f WHERE f.sha256=a.sha256)""",
                             (key, role, digest, PARSER)).fetchone()
        need(doc and a <= b <= doc[0], "Unverified file or page / 文件或页码未核实")
        if checked is not None and digest not in checked:
            file = lib.db.execute("""SELECT * FROM documents WHERE doi=? AND role=? AND sha256=?
                                    AND status='ok' ORDER BY origin DESC,path LIMIT 1""", (key, role, digest)).fetchone()
            need(file and sha(lib.path_for(file["origin"], file["path"])) == digest,
                 "File changed, rescan / 文件有变化，请重新清点")
            checked.add(digest)
        if role == "publication":
            cover = lib.db.execute("SELECT text FROM pages WHERE sha256=? AND page=1", (digest,)).fetchone()
            need(cover and check_identity(dict(paper, role=role), cover[0]) != "other_doi",
                 "Check publication identity / 正文 DOI 冲突")
        phrase = e.get("phrase")
        need(nonempty(phrase) and compact(phrase), "Missing anchor / 缺少定位短语")
        needle = compact(phrase)
        need(any(needle in compact(row[0]) for row in lib.db.execute(
            "SELECT text FROM pages WHERE sha256=? AND page BETWEEN ? AND ?", (digest, a, b))),
            "Anchor not found / 指定页无此短语")
        summary = e.get("summary", "")
        need(nonempty(summary) or (kind == "publication" and seq > 1 and chain[seq-2]["kind"] == "publication"),
             "Missing event summary / 缺少事件转述")
        records.append((key, identity, seq, kind, actor, e.get("round", ""), rating, role, digest, a, b, phrase, summary))
    if not any(e["kind"] == "response" for e in chain):
        need(not strategies, "Unknown response cannot have a strategy / 缺少答复时不填策略")
    first = feedback[0] if feedback else "unknown"
    later = feedback[-1] if len(feedback) > 1 else "unknown"
    return (key, identity, obj["topic"], speaker, first, later, encode(dict(obj, doi=key))), records


def evaluate(lib, obj, checked, seen, update, curated):
    if not curated:
        need(isinstance(obj, dict), "Invalid row / 行格式无效")
        need(not re.fullmatch(r"D\d+\.\d+", str(obj.get("id"))), "Reserved case ID / 精选编号保留")
        obj = dict(obj, source="annotation")
    issue, events = validate(lib, obj, checked)
    key = issue[:2]
    need(key not in seen, "Duplicate issue / 争议编号重复")
    seen.add(key)
    old = lib.db.execute("SELECT payload FROM issues WHERE doi=? AND id=?", key).fetchone()
    if old:
        if old[0] == issue[-1]:
            return "unchanged", issue, events, old
        need(update and json.loads(old[0]).get("source") == obj["source"],
             "Conflicting issue, use update after review / 已有不同记录，复核后显式更新")
    return ("updated" if old else "added"), issue, events, old


def import_rows(lib, items, *, update=False, curated=False):
    """Apply one batch atomically. / 整批提交，失败时回滚。"""
    prepare(lib)
    seen, checked = set(), set()
    stats = Counter()
    with lib.db:
        for n, obj in enumerate(items, 1):
            try:
                status, issue, events, old = evaluate(lib, obj, checked, seen, update, curated)
                stats[status] += 1
                if status == "unchanged":
                    continue
                if old:
                    lib.db.execute("INSERT OR IGNORE INTO previous_issues VALUES(?,?,?)", (*issue[:2], old[0]))
                    lib.db.execute("DELETE FROM issues WHERE doi=? AND id=?", issue[:2])
                lib.db.execute("INSERT INTO issues VALUES(?,?,?,?,?,?,?)", issue)
                lib.db.executemany("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", events)
                stats["events"] += len(events)
            except (KeyError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError(f"Row / 记录 {n} — {exc}") from exc
    return dict(stats)


def preflight(lib, path, *, update=False):
    """Check every record without importing any. / 一次列出各行错误，不写入争议。"""
    seen, checked = set(), set()
    with Path(path).open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if not line.strip():
                continue
            obj = {}
            try:
                obj = json.loads(line)
                status, issue, events, old = evaluate(lib, obj, checked, seen, update, False)
                yield n, issue[0], issue[1], status, len(events), ""
            except (KeyError, TypeError, ValueError, OSError, RecursionError) as error:
                info = obj if isinstance(obj, dict) else {}
                yield n, str(info.get("doi", ""))[:200], str(info.get("id", ""))[:80], "invalid", 0, str(error)[:300]


def import_legacy(lib):
    path = lib.root / "knowledge/cases.json"
    book = json.loads(path.read_bytes())
    before = {tuple(r) for r in lib.db.execute("SELECT doi,id FROM issues") if re.fullmatch(r"D\d+\.\d+", r["id"])}
    current = {(doi(p["doi"]), q["id"]) for p in book["papers"] for q in p["issues"]}
    need(before <= current, "Curated cases removed or renamed / 精选记录被移除或改名，请先核查")
    stats = import_rows(lib, legacy(book), curated=True, update=True)
    with lib.db:
        lib.set("seeded", sha(path))
    return stats


def read_jsonl(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except ValueError as e:
                    raise ValueError(f"Invalid JSON / 无效的 JSON {n}") from e
