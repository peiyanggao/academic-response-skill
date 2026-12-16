"""Inventory files, protect cohorts and persist a full snapshot. / 清点文件、隔离分组并保存完整快照。"""
import hashlib
import json
import re
from collections import Counter, defaultdict

from .disciplines import resolve
from .inputs import Inventory, catalogue, first, strip_url
from .store import compact, encode, sha

TEXT = {".txt", ".md", ".html", ".htm", ".xml"}
RESERVED = {"test", "validation", "followup", "holdout"}
FLAGGED = {"retraction_flag", "review_conflict"}


def xml_text(text):
    """Parse a local XML text layer without resolving external resources. / 仅读取 XML 自身的文本层。"""
    import xml.etree.ElementTree as ET
    if re.search(r"<!ENTITY\b", text, re.I):
        raise ValueError("xml_entity")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("invalid_xml") from exc
    if root.tag.split("}")[-1].lower() in {"error", "errors", "html"}:
        raise ValueError("unexpected_xml")
    return "\n".join(s.strip() for s in root.itertext() if s.strip())


def probe(path):
    if path.suffix.lower() in TEXT:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeError:
            return 0, "invalid_encoding"
        if path.suffix.lower() == ".xml":
            try:
                text = xml_text(text)
            except ValueError as exc:
                return 0, str(exc)
        if not text.strip() or "\x00" in text:
            return 0, "empty_text"
        if re.search(r"<input[^>]*type\s*=\s*[\"']?password|<title>\s*(?:sign in|log in|access denied|just a moment)", text, re.I):
            return 0, "login_page"
        return 1, "ok"
    if path.suffix.lower() != ".pdf":
        return 0, "unsupported_format"
    with path.open("rb") as f:
        if f.read(5) != b"%PDF-":
            return 0, "not_pdf"
        f.seek(max(0, path.stat().st_size - 4096))
        if b"%%EOF" not in f.read():
            return 0, "truncated_pdf"
    import pypdfium2 as pdf
    try:
        with pdf.PdfDocument(path) as doc:
            return (len(doc), "ok") if len(doc) else (0, "empty_pdf")
    except (pdf.PdfiumError, ValueError):
        return 0, "unreadable_pdf"


def inspect(lib, origin, rel, item, rehash, stats):
    path = lib.path_for(origin, rel)
    if not path.is_file():
        return "", 0, 0, "missing"
    if path.name.lower().endswith(".part"):
        return "", 0, 0, "partial_download"
    st = path.stat()
    key = encode(["probe-2", origin, rel, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns])
    cached = lib.db.execute("SELECT sha256,pages,status FROM file_cache WHERE key=?", (key,)).fetchone()
    if cached and not rehash:
        digest, count, status = cached
        stats["cache_hits"] += 1
    else:
        digest = sha(path)
        count, status = probe(path)
        end = path.stat()
        if (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) != (end.st_ino, end.st_size, end.st_mtime_ns, end.st_ctime_ns):
            return "", 0, 0, "changed_during_scan"
        lib.db.execute("INSERT OR REPLACE INTO file_cache VALUES(?,?,?,?)", (key, digest, count, status))
        stats["hashed"] += 1
    if status == "ok":
        declared_status = first(item, ("status", "state", "validation_status")).lower()
        if item.get("_undeclared"):
            status = "undeclared_file"
        elif (re.search(r"fail|invalid|mismatch|pending|error|partial|missing|blocked|unverified|"
                        r"need[s_ ]*review|retry|unavailable|denied|restricted|失败|受限|未通过|待复核|缺失|未验证|未完成",
                        declared_status) or item.get("verified") is False):
            status = "check_source_status"
        for fields, value, error in [(("sha256", "sha_256", "checksum_sha256"), digest, "hash_mismatch"),
                                     (("bytes", "size_bytes", "file_size"), st.st_size, "size_mismatch"),
                                     (("pages", "page_count"), count, "page_mismatch")]:
            expected = first(item, fields).lower()
            if expected and expected != str(value):
                status = error
                break
    return digest, st.st_size, count, status


def cohorts(lib, inv, documents):
    """Take the transitive closure over version identifiers, including prior assignments.
    把同篇的关联版本与已有分组一起处理。
    """
    parent = {}

    def root(k):
        parent.setdefault(k, k)
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    def join(a, b):
        x, y = root(a), root(b)
        parent[max(x, y)] = min(x, y)

    locks = inv.locks.copy()
    previous = list(lib.db.execute("SELECT * FROM assignments"))
    for a in previous:
        key = a["doi"]
        if key in locks and locks[key] != a["cohort"]:
            raise ValueError("Historical assignment changed / 已有分组变化 " + key)
        locks[key] = a["cohort"]
        join(key, a["family"])
    for a, b in lib.db.execute("SELECT child,parent FROM relations"):
        join(a, b)
    for a, b in inv.relations:
        join(a, b)
    identifiers = {}
    for k, value in lib.db.execute("SELECT doi,token FROM identities ORDER BY doi"):
        identifiers.setdefault(value, k)
    identity_rows = []
    for k, data in inv.papers.items():
        root(k)
        for value in (data.get("pmcid", ""), compact(data.get("title", ""))):
            if not value or not (re.fullmatch(r"PMC[0-9]+", value) or len(value) >= 25):
                continue
            identity_rows.append((k, value))
            other = identifiers.setdefault(value, k)
            if other != k:
                join(other, k)
                for first_key, second in ((k, other), (other, k)):
                    inv.flag(first_key, "catalogue", "possible_version", second, True)
    docs = defaultdict(set)
    for row in documents:
        if row[4] and row[5] and row[7] == "ok":
            docs[row[4]].add((row[2], row[3]))
    for row in lib.db.execute("SELECT sha256,doi,role FROM trusted_hashes"):
        if row[0] in docs:
            docs[row[0]].add((row[1], row[2]))
    for digest, pairs in docs.items():
        if len(pairs) > 1:
            for k, kind in sorted(pairs):
                inv.flag(k, kind, "shared_file", digest, True)
                join(k, min(pairs)[0])
    groups = defaultdict(set)
    for k, g in locks.items():
        groups[root(k)].add(g)
        if g in FLAGGED:
            inv.flag(k, "register", g, block=True)
    for k in json.loads(lib.state("protected_dois", "[]")):
        if k in inv.papers and k not in locks:
            raise ValueError("Protected DOI missing from register / 受保护的 DOI 缺少既往分组 " + k)
    for k, meta in inv.papers.items():
        group = groups[root(k)]
        if len(group) > 1:
            inv.flag(k, "cohort", "family_conflict", ",".join(sorted(group)), True)
        meta["cohort"] = locks.get(k, next(iter(group)) if len(group) == 1 else "unassigned")
        meta["family"] = root(k)
    bad = {root(k) for k in inv.blocked}
    for k in inv.papers:
        if root(k) in bad and k not in inv.blocked:
            inv.flag(k, "cohort", "family_needs_review", block=True)
    return [(k, v) for k, v in identity_rows if k not in inv.blocked]


def scan(lib, register=None, rehash=False):
    inv = Inventory(lib)
    inv.project(register)
    inv.transfer()
    label_rows = resolve(inv, catalogue)
    stats = Counter()
    pending = lib.state("inbox")
    if pending and pending != str(lib.inbox):
        raise ValueError("Use a separate work directory for a different inbox / 不同转入目录请分别存放索引")
    if lib.state("register") == "1" and not inv.matched_register:
        raise ValueError("Missing historical register / 找不到上次的历史对照表")
    if not inv.papers and lib.db.execute("SELECT 1 FROM papers LIMIT 1").fetchone():
        raise ValueError("Empty scan refused / 已拒绝空清单替换")
    documents = []
    for (origin, rel), (key, kind, item) in sorted(inv.files.items()):
        try:
            digest, size, pages, status = inspect(lib, origin, rel, item, rehash, stats)
        except OSError as exc:
            digest, size, pages, status = "", 0, 0, "read_error"
            inv.flag(key, rel, status, type(exc).__name__)
        if status == "ok" and not kind:
            status = "unknown_role"
        if status != "ok":
            inv.flag(key, rel, status, kind, status in ("hash_mismatch", "size_mismatch", "page_mismatch"))
        documents.append((origin, rel, key, kind, digest, size, pages, status,
                          first(item, ("version", "publication_version", "document_version")),
                          first(item, ("round", "round_id", "review_round")),
                          strip_url(first(item, ("source_url", "source_page", "url", "download_url"))),
                          first(item, ("sha256", "sha_256", "checksum_sha256")).lower()))
        if len(documents) % 100 == 0:
            lib.db.commit()
    identities = cohorts(lib, inv, documents)
    paper_rows = []
    for k, r in inv.papers.items():
        paper_rows.append((k, *(r.get(f, "") for f in ("title", "journal", "published", "pmcid", "article_type", "study",
                                                       "family", "cohort", "code")), int(k in inv.blocked),
                           encode(sorted(r["sources"])), encode(r["progress"])))
    with lib.db:
        if not lib.state("baseline"):
            previous = defaultdict(set)
            for k, role, digest in lib.db.execute("SELECT doi,role,sha256 FROM documents WHERE origin='project' AND status='ok'"):
                previous[k].add((role, digest))
            initial = {k for k, sources in lib.db.execute("SELECT doi,sources FROM papers")
                       if any(not s.startswith("inbox") for s in json.loads(sources))}
            if not initial:
                initial = {k for k, data in inv.papers.items()
                           if any(not s.startswith("inbox") for s in data["sources"])}
                for origin, path, k, role, digest, size, pages, status, *_ in documents:
                    if origin == "project" and status == "ok":
                        previous[k].add((role, digest))
            lib.db.executemany("INSERT INTO baseline VALUES(?,?)", [(k, encode(sorted(previous[k]))) for k in initial])
            lib.set("baseline", "1")
        lib.db.execute("DELETE FROM documents")
        lib.db.execute("DELETE FROM findings")
        lib.db.execute("DELETE FROM paper_disciplines")
        lib.db.execute("DELETE FROM papers")
        lib.db.executemany("INSERT INTO papers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", paper_rows)
        lib.db.executemany("INSERT INTO paper_disciplines VALUES(?,?,?,?,?)", label_rows)
        lib.db.executemany("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", documents)
        lib.db.executemany("INSERT INTO findings VALUES(?,?,?,?)", inv.notices)
        lib.db.executemany("INSERT OR IGNORE INTO identities VALUES(?,?)", identities)
        lib.db.executemany("INSERT OR IGNORE INTO relations VALUES(?,?)",
                           [(a, b) for a, b in inv.relations if a not in inv.blocked])
        lib.db.execute("""INSERT OR IGNORE INTO history
            SELECT origin,path,doi,role,sha256,bytes,pages,version,round,source FROM documents WHERE status='ok'""")
        lib.db.execute("""INSERT OR IGNORE INTO trusted_hashes
            SELECT d.sha256,d.doi,d.role FROM documents d JOIN papers p USING(doi)
            WHERE d.status='ok' AND (p.blocked=0 OR d.origin='project')""")
        lib.db.execute("""INSERT OR IGNORE INTO assignments
            SELECT doi,cohort,family,'historical' FROM papers
            WHERE cohort!='unassigned' AND (blocked=0 OR cohort IN ('retraction_flag','review_conflict'))""")
        lib.set("register", int(inv.matched_register))
        lib.set("protected_dois", encode(sorted(set(inv.locks) | set(json.loads(lib.state("protected_dois", "[]"))))))
        lib.set("inbox", lib.inbox)
        lib.set("catalogues", encode(inv.catalogues))
        lib.set("incoming", len(inv.incoming))
        lib.set("scan", encode({"papers": len(inv.papers), "files": len(documents), "notices": len(inv.notices)}))
    return {**json.loads(lib.state("scan")), **stats, "incoming": len(inv.incoming)}


def allocate(lib, seed, percent):
    """Explicit, stable reservation before reading development text. / 取证前显式分组并固定。"""
    if not 0 < percent < 100 or not seed.strip():
        raise ValueError("Invalid split / 分组参数无效")
    method = "sha256:" + str(percent) + ":" + seed
    if lib.state("split", method) != method:
        raise ValueError("Different split already locked / 已锁定另一分组方案")
    allocated = Counter()
    with lib.db:
        lib.set("split", method)
        for r in lib.db.execute("""SELECT DISTINCT family FROM papers p WHERE cohort='unassigned' AND blocked=0
                      AND EXISTS (SELECT 1 FROM documents d WHERE d.doi=p.doi
                                  AND d.role IN ('peer_review','decision_letter') AND d.status='ok')""").fetchall():
            family = r[0]
            x = int(hashlib.sha256((seed + "\n" + family).encode()).hexdigest()[:16], 16)
            group = "holdout" if x % 100 < percent else "development"
            members = lib.db.execute("SELECT doi FROM papers WHERE family=? AND cohort='unassigned' AND blocked=0", (family,)).fetchall()
            lib.db.executemany("INSERT INTO assignments VALUES(?,?,?,?)", [(k[0], group, family, method) for k in members])
            lib.db.execute("UPDATE papers SET cohort=? WHERE family=? AND cohort='unassigned' AND blocked=0", (group, family))
            allocated[group] += len(members)
    return dict(allocated)
