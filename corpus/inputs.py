"""Read manifests, catalogues and an unpacked transfer without changing them.
只读现有清单和解压后的转入资料。
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .disciplines import collect
from .store import compact, doi, safe

ROLES = ("publication", "peer_review", "author_response", "decision_letter")
ALIASES = {"article": "publication", "paper": "publication", "fulltext": "publication",
           "published": "publication", "正文": "publication", "review": "peer_review",
           "reviewer_report": "peer_review", "peer_review_file": "peer_review", "审稿": "peer_review",
           "response": "author_response", "author_reply": "author_response", "rebuttal": "author_response",
           "editor_letter": "decision_letter", "decision": "decision_letter"}
FIELDS = {
    "doi": ("doi", "article_doi", "论文doi"), "title": ("title", "article_title", "文章名称", "论文标题", "题名"),
    "journal": ("journal", "journal_name", "期刊", "期刊名称"), "pmcid": ("pmcid",),
    "published": ("published_online", "online_publication_date", "published_date", "publication_date", "date",
                  "online_date", "published", "首次在线日期", "首次在线发表日期"),
    "article_type": ("article_type", "publication_type", "文章类型"),
    "study": ("study_design", "study", "研究设计"),
}
PROGRESS = ("publication_state", "publication_status", "peer_review_state", "peer_review_status",
            "review_status", "publication_version", "missing", "missing_items", "正文状态",
            "审稿档案状态", "审稿状态", "缺失项", "status", "reason", "原因")
HISTORICAL = {"development", "test", "validation", "followup", "early_read", "screened",
              "retraction_flag", "review_conflict"}


def first(obj, keys):
    for key in keys:
        v = obj.get(key)
        if isinstance(v, (str, float, int)) and str(v).strip():
            return str(v).strip()
    return ""


def base_fields(row):
    row = {str(k).strip().lower(): v for k, v in row.items()}
    return {key: first(row, aliases) for key, aliases in FIELDS.items()}


def strip_url(value):
    try:
        u = urlsplit(value)
        if u.scheme in ("http", "https") and u.hostname and not u.username and not u.password:
            return urlunsplit((u.scheme, u.netloc, u.path, "", ""))
    except ValueError:
        pass
    return ""


def role(name):
    s = re.sub(r"[ -]+", "_", str(name).strip().lower())
    s = re.sub(r"\.[a-z0-9]+$", "", s)
    for label in (*ROLES, *ALIASES):
        if s == label or re.fullmatch(re.escape(label) + r"(?:_(?:(?:v|r)?\d+|accepted|published|manuscript|html|web|full|version_?\d+))+", s):
            return ALIASES.get(label, label)
    return ""


def declarations(meta):
    """Allow a list or role-keyed file records, including independent letters.
    支持数组和按类型分组的记录，独立信件单列。
    """
    def visit(value, hint=""):
        if isinstance(value, list):
            for item in value:
                yield from visit(item, hint)
        elif isinstance(value, str):
            yield hint, {"path": value}
        elif isinstance(value, dict):
            if hint or set(value) & {"path", "file", "local_path", "filename", "role", "type", "kind", "category",
                                     "relative_path", "sha256", "local_file", "local_relpath", "file_type"}:
                yield hint, value
            else:
                for key, item in value.items():
                    yield from visit(item, role(key))
        elif value is not None:
            yield hint, {}
    for key in ("files", "documents", "attachments", "artifacts"):
        if key in meta:
            yield from visit(meta[key])
    for key in (*ROLES, "review", "author_reply", "editor_letter"):
        if key in meta and isinstance(meta[key], (list, dict)):
            yield from visit(meta[key], role(key))


def catalogue(path):
    if path.suffix == ".xlsx":
        import openpyxl
        with path.open("rb") as stream:
            wb = openpyxl.load_workbook(stream, read_only=True, data_only=True, keep_links=False)
            try:
                page = wb["文章清单"]
                page.reset_dimensions()
                it = page.iter_rows(values_only=True)
                for n, row in enumerate(it, 1):
                    labels = [str(c or "").strip().lower() for c in row]
                    if set(FIELDS["doi"]) & set(labels):
                        if len([x for x in labels if x]) != len(set(labels) - {""}):
                            raise ValueError("duplicate_catalogue_header")
                        break
                    if n >= 40:
                        raise ValueError("missing_doi_header")
                else:
                    raise ValueError("empty_catalogue")
                for row in it:
                    if any(row):
                        yield dict(zip(labels, row))
            finally:
                wb.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            labels = [str(k).lower().strip() for k in reader.fieldnames or []]
            if not set(FIELDS["doi"]) & set(labels):
                raise ValueError("missing_doi_header")
            if len(labels) != len(set(labels)):
                raise ValueError("duplicate_catalogue_header")
            for record in reader:
                if None in record:
                    raise ValueError("extra_catalogue_fields")
                yield {str(k).strip().lower(): v for k, v in record.items()}


class Inventory:
    def __init__(self, lib):
        self.lib = lib
        self.papers = {}
        self.labels = defaultdict(list)
        self.files = {}
        self.notices = []
        self.locks = {}
        self.blocked = set()
        self.incoming = set()
        self.relations = []
        self.catalogues = {}
        self.matched_register = False

    def flag(self, key, where, why, note="", block=False):
        self.notices.append((key or "", str(where), why, str(note)[:300]))
        if key and block:
            self.blocked.add(key)

    def paper(self, raw, source, where, expected=""):
        data = base_fields(raw)
        try:
            key = doi(data.pop("doi"))
        except ValueError:
            self.flag(expected, where, "invalid_doi", block=True)
            return None
        if expected and expected != key:
            self.flag(expected, where, "doi_conflict", key, True)
            self.flag(key, where, "doi_conflict", expected, True)
            return None
        row = self.papers.setdefault(key, {"sources": set(), "progress": {}, "code": ""})
        collect(self, key, raw, where)
        for field, value in data.items():
            if not value:
                continue
            if field == "pmcid":
                value = value.upper()
                if value.isdigit():
                    value = "PMC" + value
                if not re.fullmatch(r"PMC[1-9][0-9]*", value):
                    self.flag(key, where, "invalid_pmcid", block=True)
                    continue
            previous = row.get(field)
            if previous and compact(value) != compact(previous):
                self.flag(key, where, "metadata_difference", field, field in ("pmcid", "journal", "title"))
            if not previous:
                row[field] = value
        if source.startswith("inbox"):
            self.incoming.add(key)
        row["sources"].add(source)
        if source.endswith(("retry.csv", "download_status.csv")):
            statuses = {k: str(raw[k])[:160] for k in PROGRESS if raw.get(k) and "://" not in str(raw[k])}
            if statuses:
                row["progress"].setdefault(source, []).append(statuses)
        if str(raw.get("is_retracted", raw.get("retracted", ""))).lower() in ("1", "true", "yes", "已撤稿"):
            self.flag(key, where, "retraction_flag", block=True)
        for field in ("family_doi", "version_of", "original_doi", "parent_doi", "is_version_of", "correction_of"):
            if raw.get(field):
                try:
                    self.relations.append((key, doi(raw[field])))
                except ValueError:
                    self.flag(key, where, "invalid_relation", field, True)
        return key

    def lock(self, key, group, code=""):
        if group not in HISTORICAL or self.locks.get(key, group) != group:
            raise ValueError("Historical group conflict / 既往分组冲突 " + key)
        self.locks[key] = group
        if code:
            if self.papers[key]["code"] not in ("", code):
                raise ValueError("Case identifier conflict / 案例编号冲突 " + key)
            self.papers[key]["code"] = code

    def file(self, origin, rel, key, kind, item):
        rel = str(rel).replace("\\", "/")
        try:
            self.lib.path_for(origin, rel)
        except ValueError:
            self.flag(key, rel, "unsafe_path", block=True)
            return
        old = self.files.get((origin, rel))
        if old:
            if old[:2] != (key, kind) or old[2] != item:
                self.flag(key, rel, "duplicate_declaration", block=True)
                self.blocked.add(old[0])
            return
        self.files[origin, rel] = (key, kind, item)

    def read_table(self, origin, path):
        loc = path.relative_to(self.lib.root if origin == "project" else self.lib.inbox).as_posix()
        source = origin + "/" + loc
        keys = set()
        for n, row in enumerate(catalogue(path), 1):
            key = self.paper(row, source, source + "#" + str(n))
            if key in keys and path.name != "retry.csv":
                self.flag(key, loc, "duplicate_row", n)
            if key:
                keys.add(key)
        self.catalogues[source] = len(keys)
        return keys

    def project(self, register=None):
        root = self.lib.root
        for rel in ("materials/manifest.json", "materials/validation/manifest.json", "materials/followup/manifest.json"):
            path = safe(root, rel)
            if not path.exists():
                continue
            records = json.loads(path.read_bytes())
            items = records.items() if isinstance(records, dict) else ((r["code"], r) for r in records)
            for code, record in items:
                key = self.paper(record, "manifest", rel)
                if not key or not re.fullmatch("[DTVF][0-9]+", code):
                    raise ValueError("Invalid local manifest / 本地清单无效 " + rel)
                self.lock(key, {"D": "development", "T": "test", "V": "validation", "F": "followup"}[code[0]], code)
                for kind in ROLES[:2]:
                    item = record[kind]
                    file = item.get("file", code + "/" + kind + ".pdf")
                    if not str(file).endswith(code + "/" + kind + ".pdf") or str(file).startswith("/"):
                        raise ValueError("Invalid manifest path / 清单路径异常 " + str(file))
                    self.file("project", path.parent.relative_to(root) / file, key, kind, item)
        if register is None:
            choices = sorted((root / "docs").glob("review-*/doi-register.json"))
            register = choices[-1] if choices else None
        if register:
            data = json.loads(Path(register).read_bytes())
            if data.get("schema_version") != 1:
                raise ValueError("Unknown register / 未识别的历史对照表")
            for k, item in data["by_doi"].items():
                key = self.paper({"doi": k, "journal": item.get("journal"), "title": item.get("historical_title"),
                                  "pmcid": item.get("historical_pmcid")}, "register", "register")
                self.lock(key, item["group"], item.get("case_id", ""))
                for kind, f in item.get("files", {}).items():
                    rec = self.files.get(("project", f["path"]))
                    if rec and (key, kind, f["sha256"]) != (*rec[:2], rec[2]["sha256"]):
                        raise ValueError("Historical digest conflict / 历史校验值冲突 " + k)
                    if not rec:
                        self.file("project", f["path"], key, kind, f)
            self.matched_register = True
        book = safe(root, "CNS及Nature系列_公开审稿材料.xlsx")
        if book.is_file():
            self.read_table("project", book)
        previous = safe(self.lib.work, "baseline/download_queue.csv")
        if previous.is_file():
            source = "baseline/download_queue.csv"
            keys = set()
            for n, row in enumerate(catalogue(previous), 1):
                key = self.paper(row, source, source + "#" + str(n))
                if key:
                    keys.add(key)
            self.catalogues[source] = len(keys)
        knowledge = safe(root, "knowledge/cases.json")
        if knowledge.is_file():
            for p in json.loads(knowledge.read_bytes())["papers"]:
                key = self.paper(p, "knowledge", "knowledge/cases.json")
                self.lock(key, "development", p["code"])
            selection = safe(root, "knowledge/runtime_cases.json")
            if selection.is_file():
                for p in json.loads(selection.read_bytes())["papers"]:
                    k = doi(p["doi"])
                    if self.locks.get(k) == "development" and self.papers[k]["code"] == p["code"]:
                        collect(self, k, dict(p, discipline_basis="provisional"),
                                "knowledge/runtime_cases.json#" + p["code"])

    def transfer(self):
        folder = self.lib.inbox
        if not folder.is_dir():
            raise ValueError("Missing inbox / 转入目录不存在")
        bases = [folder]
        for path in sorted(folder.iterdir()):
            if path.is_symlink():
                self.flag("", path.name, "unsafe_path")
            elif path.is_dir() and path.name not in ("materials", "by_doi", "data", "progress") and not path.name.startswith("."):
                bases.append(path)
            elif path.is_file() and path.suffix.lower() in (".zip", ".pdf", ".part"):
                self.flag("", path.name, "unassigned_file")
        for base in bases:
            books = set()
            status = None
            book = base / "CNS及Nature系列_公开审稿材料.xlsx"
            candidates = [book] if book.exists() else sorted(p for p in base.glob("*.xlsx") if not p.name.startswith(("~$", ".")))
            if len(candidates) > 1:
                self.flag("", base.name, "ambiguous_workbooks")
                candidates = []
            for p in candidates:
                if not p.is_symlink():
                    books = self.read_table("inbox", p)
            for rel in ("progress/download_status.csv", "progress/retry.csv", "data/download_queue.csv", "catalog.csv"):
                try:
                    p = safe(base, rel)
                except ValueError:
                    self.flag("", rel, "unsafe_path")
                    continue
                if p.is_file():
                    keys = self.read_table("inbox", p)
                    if rel.endswith("download_status.csv"):
                        status = keys
            if books and status is not None:
                for k in sorted(books ^ status):
                    self.flag(k, base.name, "status_missing" if k in books else "not_in_workbook")
            for rel in ("materials/by_doi", "by_doi"):
                try:
                    path = safe(base, rel)
                except ValueError:
                    self.flag("", rel, "unsafe_path")
                    continue
                if path.is_dir():
                    self.directories(path)
            if base == folder and folder.name == "by_doi":
                self.directories(base)
            if base.parent == folder and (base / "metadata.json").exists() and folder.name != "by_doi":
                self.directory(base)
        if any(not p.name.startswith(".") for p in folder.iterdir()) and not self.incoming:
            self.flag("", "inbox", "no_recognized_articles")

    def directories(self, path):
        for entry in sorted(path.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_symlink() or not entry.is_dir():
                self.flag("", entry.relative_to(self.lib.inbox), "unsafe_path" if entry.is_symlink() else "unassigned_file")
            else:
                self.directory(entry)

    def directory(self, folder):
        rel = folder.relative_to(self.lib.inbox)
        meta = folder / "metadata.json"
        try:
            guess = doi(folder.name.replace("_", "/", 1))
        except ValueError:
            guess = ""
        if meta.is_symlink():
            self.flag(guess, rel, "unsafe_path", block=True)
            return
        if meta.is_file():
            try:
                obj = json.loads(meta.read_text(encoding="utf-8-sig"))
                if not isinstance(obj, dict):
                    raise ValueError()
            except (ValueError, OSError, RecursionError):
                self.flag(guess, rel, "invalid_metadata", block=True)
                return
        else:
            obj = {"doi": guess}
            self.flag(guess, rel, "missing_metadata", block=True)
        key = self.paper(obj, "inbox/metadata", rel)
        if not key:
            if guess:
                self.blocked.add(guess)
            return
        slug = re.sub(r'[\\/:*?"<>|]', "_", key)
        if guess and key != guess and not re.fullmatch(re.escape(slug) + r"(?:_[0-9a-f]{6,64})?", folder.name.lower()):
            self.flag(key, rel, "doi_conflict", guess, True)
            self.flag(guess, rel, "doi_conflict", key, True)
            return
        declared = set()
        for hint, item in declarations(obj):
            raw = first(item, ("path", "file", "relative_path", "local_path", "filename", "local_file", "local_relpath"))
            label = first(item, ("role", "kind", "category", "type", "file_type"))
            kind = role(label) or hint
            if not raw:
                self.flag(key, rel, "unlocated_declaration", kind)
                continue
            name = raw.replace("\\", "/")
            try:
                safe(folder, name)
                parts = name.split("/")
                if len(parts) > 1:
                    if folder.name not in parts or parts[-2] != folder.name:
                        raise ValueError()
                    prefix = "/".join(parts[:-1])
                    if prefix != str(rel.as_posix()) and not rel.as_posix().endswith("/" + prefix):
                        raise ValueError()
                name = parts[-1]
                safe(folder, name)
            except ValueError:
                self.flag(key, rel, "unsafe_path", block=True)
                continue
            if label and not kind and label.lower() not in ("pdf", "html", "txt", "xml", "application/pdf"):
                self.flag(key, rel / name, "unknown_role", label)
            else:
                kind = kind or role(name)
            if (hint and hint != kind) or (kind and role(name) and kind != role(name)):
                self.flag(key, rel / name, "role_conflict", block=True)
                continue
            declared.add(name)
            self.file("inbox", rel / name, key, kind, item)
        for path in sorted(folder.iterdir()):
            name = path.name
            if path == meta or name.startswith(".") or name in declared:
                continue
            if path.is_symlink() or not path.is_file():
                self.flag(key, rel / name, "unsafe_path" if path.is_symlink() else "nested_directory")
                continue
            kind = role(name)
            self.flag(key, rel / name, "partial_download" if name.endswith(".part") else "undeclared_file")
            if not name.lower().endswith(".part"):
                self.file("inbox", rel / name, key, kind, {"_undeclared": True})
