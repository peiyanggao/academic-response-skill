"""Local storage, stable identities and safe paths. / 本地存储、稳定标识和路径约束。"""
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit


def doi(value):
    """Strip citation wrappers while preserving internal DOI punctuation. / 去除引用外壳，保留标识内的标点。"""
    s = unicodedata.normalize("NFKC", str(value or "")).strip().strip('<>"“”')
    s = re.sub(r"^doi\s*:\s*", "", s, flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", s, re.I):
        s = unquote(urlsplit(s).path.lstrip("/"))
    s = s.strip().lower().rstrip(".,。")
    for left, right in (("(", ")"), ("[", "]")):
        while s.endswith(right) and s.count(left) < s.count(right):
            s = s[:-1]
    if not re.fullmatch(r"10\.\d{4,9}/[^\s<>\x00-\x1f\\]+", s):
        raise ValueError("invalid_doi")
    return s


def compact(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).lower() if c.isalnum() and c != "ʼ")


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe(base, relative):
    """Reject symlinks and path traversal at every component. / 拒绝目录穿越与任一层的符号链接。"""
    parts = str(relative).replace("\\", "/").split("/")
    if not parts or any(p in ("", ".", "..") or ":" in p or "\x00" in p for p in parts):
        raise ValueError("unsafe_path")
    path = base
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("unsafe_path")
    return path


@contextmanager
def atomic(path):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8", newline="") as f:
        tmp = Path(f.name)
        try:
            yield f
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp, path)
        finally:
            if tmp.exists():
                tmp.unlink()


# Cache rows are immutable by digest. Current views always join the active inventory.
# 缓存以文件摘要为键。当前结果只关联本次清点的文件。
SCHEMA = """
CREATE TABLE IF NOT EXISTS papers(
 doi TEXT PRIMARY KEY, title TEXT, journal TEXT, published TEXT, pmcid TEXT, article_type TEXT,
 study TEXT, family TEXT NOT NULL, cohort TEXT NOT NULL, code TEXT, blocked INT NOT NULL,
 sources TEXT NOT NULL, progress TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS paper_groups ON papers(family,cohort);
CREATE TABLE IF NOT EXISTS paper_disciplines(
 doi TEXT NOT NULL REFERENCES papers ON DELETE CASCADE, tag TEXT NOT NULL,
 basis TEXT NOT NULL CHECK(basis IN ('manual','source','inferred','provisional')),
 location TEXT NOT NULL, selected INT NOT NULL CHECK(selected IN (0,1)),
 PRIMARY KEY(doi,basis,location,tag)
);
CREATE INDEX IF NOT EXISTS selected_disciplines ON paper_disciplines(tag,doi) WHERE selected=1;
CREATE TABLE IF NOT EXISTS documents(
 origin TEXT, path TEXT, doi TEXT REFERENCES papers, role TEXT, sha256 TEXT, bytes INTEGER,
 pages INTEGER, status TEXT, version TEXT, round TEXT, source TEXT, expected TEXT,
 PRIMARY KEY(origin,path)
);
CREATE INDEX IF NOT EXISTS docs_doi ON documents(doi,role);
CREATE INDEX IF NOT EXISTS docs_hash ON documents(sha256);
CREATE TABLE IF NOT EXISTS findings(doi TEXT, location TEXT, reason TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS file_cache(
 key TEXT PRIMARY KEY, sha256 TEXT NOT NULL, pages INT NOT NULL, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assignments(
 doi TEXT PRIMARY KEY, cohort TEXT NOT NULL, family TEXT NOT NULL, method TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identities(
 doi TEXT, token TEXT, PRIMARY KEY(doi,token)
);
CREATE TABLE IF NOT EXISTS relations(
 child TEXT, parent TEXT, PRIMARY KEY(child,parent)
);
CREATE TABLE IF NOT EXISTS baseline(
 doi TEXT PRIMARY KEY, files TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history(
 origin TEXT, path TEXT, doi TEXT, role TEXT, sha256 TEXT, bytes INTEGER, pages INTEGER,
 version TEXT, round TEXT, source TEXT, PRIMARY KEY(origin,path,doi,role,sha256)
);
CREATE INDEX IF NOT EXISTS history_hash ON history(sha256,doi,role);
CREATE TABLE IF NOT EXISTS trusted_hashes(
 sha256 TEXT, doi TEXT, role TEXT, PRIMARY KEY(sha256,doi,role)
);
CREATE INDEX IF NOT EXISTS docs_active ON documents(doi,role,sha256,status);
CREATE TABLE IF NOT EXISTS extracted(
 sha256 TEXT PRIMARY KEY, extractor TEXT NOT NULL, pages INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS pages(
 sha256 TEXT, page INT, text TEXT, chars INT, PRIMARY KEY(sha256,page)
);
CREATE TABLE IF NOT EXISTS segments(
 sha256 TEXT, seq INT, page INT, stop INT, speaker TEXT, round TEXT, point TEXT,
 section TEXT, text TEXT, PRIMARY KEY(sha256,seq)
);
CREATE TABLE IF NOT EXISTS failures(sha256 TEXT PRIMARY KEY, error TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS issues(
 doi TEXT, id TEXT, topic TEXT, actor TEXT, feedback TEXT, later TEXT,
 payload TEXT NOT NULL, PRIMARY KEY(doi,id)
);
CREATE TABLE IF NOT EXISTS events(
 doi TEXT, id TEXT, seq INT, kind TEXT, speaker TEXT, round TEXT, assessment TEXT,
 role TEXT, sha256 TEXT, first INT, last INT, phrase TEXT, summary TEXT,
 PRIMARY KEY(doi,id,seq), FOREIGN KEY(doi,id) REFERENCES issues ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS active_docs AS
 SELECT DISTINCT d.doi,d.role,d.sha256,d.pages FROM documents d JOIN papers p USING(doi)
 WHERE d.status='ok' AND p.cohort='development' AND p.blocked=0;
CREATE VIEW IF NOT EXISTS active_segments AS
 SELECT a.doi,a.role,s.* FROM active_docs a JOIN segments s USING(sha256);
"""


class Library:
    def __init__(self, root, work=None, inbox=None):
        self.root = Path(root).resolve()
        raw_work = Path(work or self.root / "corpus-local")
        raw_inbox = Path(inbox or raw_work / "inbox")
        if raw_work.is_symlink() or raw_inbox.is_symlink():
            raise ValueError("Use real directories / 请使用实际目录")
        self.work, self.inbox = raw_work.resolve(), raw_inbox.resolve()
        if self.work == self.inbox or self.inbox in self.work.parents:
            raise ValueError("Keep outputs outside the inbox / 输出须在转入目录之外")
        self.work.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = safe(self.work, "library.sqlite3")
        self.db = sqlite3.connect(self.path, timeout=15)
        if os.name == "posix":
            self.path.chmod(0o600)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        if self.db.execute("PRAGMA user_version").fetchone()[0] not in (0, 1):
            raise ValueError("Incompatible database / 数据库版本不兼容")
        self.db.executescript(SCHEMA)
        self.db.execute("PRAGMA user_version=1")

    def state(self, key, fallback=""):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return row[0] if row else fallback

    def set(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO state VALUES(?,?)", (key, str(value)))

    def path_for(self, origin, rel):
        return safe({"project": self.root, "inbox": self.inbox}[origin], rel)

    def close(self):
        self.db.close()
