"""Check local reservations against release sources. / 依据本机分组核对发布材料。"""
import argparse
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote

from .transfer import HELD, allowed_records, read, table, unique

FLAGGED = {"retraction_flag", "review_conflict"}
PUBLIC_PATHS = ("README.md", "docs/validation.md", "docs/stars.svg", ".gitattributes", ".gitignore")
PUBLIC_DIRS = (".github", "knowledge", "academic-response", "corpus", "scripts")
# Pin the exact public review PDF used in the two documentation examples.
# 只认可两份说明中已经审核的同一份公开审稿 PDF。
REVIEW_PDF = (
    "https://static-content.springer.com/esm/art%3A10.1038%2F"
    "s41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf"
)
REVIEW_LINK = re.compile(r"\]\((https://static-content\.springer\.com/esm/art%3A([^()\s/]+)/MediaObjects/[^()\s#]+\.pdf)#page=(\d+)\)")
PAGES = {"README.md": {"2": 2, "8": 2, "9": 2}, "docs/validation.md": {"2": 1, "8": 1}}


def transfer_blocked(plan_path, freeze_path, catalog_path, curated):
    """Only read metadata. All transfer identities except published, approved cases stay private."""
    plan, freeze = read(plan_path), read(freeze_path)
    allowed_records(plan, freeze, "skill")
    catalog = unique(table(catalog_path))
    if catalog.keys() != unique(plan["records"]).keys() or any(
            "title" not in catalog[r["doi"]] or "pmcid" not in catalog[r["doi"]]
            or r["title"] != catalog[r["doi"]]["title"] for r in plan["records"]):
        raise ValueError("Transfer identities changed / 语料身份清单不一致")
    return {r["doi"]: dict(catalog[r["doi"]], release_group=r["group"]) for r in plan["records"]
            if r["group"] != "previous_development" or r["doi"] not in curated}


def normalized(text):
    text = unicodedata.normalize("NFKC", text)
    return " ".join(unicodedata.normalize("NFKC", unquote(unquote(text))).casefold().split())


def public_files(root, isolated):
    """Scan the entire isolated checkout, or only public source paths in a mixed local tree."""
    if isolated:
        paths = root.rglob("*")
    else:
        paths = [root / name for name in PUBLIC_PATHS if (root / name).exists() or (root / name).is_symlink()]
        for name in PUBLIC_DIRS:
            folder = root / name
            if folder.is_symlink():
                raise ValueError("Unexpected public path / 公开文件路径异常")
            paths.extend(p for p in folder.rglob("*") if "offline" not in p.relative_to(root).parts and
                         (p.is_symlink() or p.suffix in (".md", ".py", ".json", ".yaml", ".yml")))
    for path in paths:
        if path.is_symlink() or path.resolve() != path:
            raise ValueError("Unexpected public path / 公开文件路径异常")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("Unexpected public path / 公开文件路径异常")
        yield path


def reviewed_links(name, body, eligible):
    if name not in PAGES or not eligible:
        return body, 0
    pages = Counter()

    def check(match):
        url, encoded, page = match.groups()
        if normalized(encoded) in eligible and url == REVIEW_PDF:
            pages[page] += 1
            return "]"
        return match.group(0)

    stripped = REVIEW_LINK.sub(check, body)
    if pages and dict(pages) != PAGES[name]:
        raise ValueError("Review example links / 请核对公开示例链接 " + name)
    return stripped, sum(pages.values())


def quarantine_check(db, root, extra=None, *, isolated=False):
    """Check distribution inputs against private reservations. / 依据本地保留名单检查分发输入。"""
    root = Path(root).resolve()
    blocked = {row["doi"]: row for row in db.execute("SELECT doi,title,pmcid,cohort,blocked FROM papers")
               if row["cohort"] in HELD or row["blocked"]}
    for row in db.execute("SELECT doi,cohort FROM assignments"):
        if row["cohort"] in HELD | FLAGGED:
            blocked.setdefault(row["doi"], {"title": "", "pmcid": ""})
    extra = extra or {}
    denied = {normalized(k) for k in blocked}
    eligible = {normalized(k) for k, r in extra.items() if r.get("release_group") == "development"} - denied
    identities = denied | {normalized(k) for k in extra}
    all_rows = [*blocked.values(), *extra.values()]
    tokens = identities | {s.replace("/", "_") for s in identities} | {
        normalized(r["pmcid"]) for r in all_rows if r["pmcid"]}
    titles = {normalized(r["title"]) for r in all_rows if r["title"] and len(r["title"]) > 24}
    count = reviewed = 0
    for path in public_files(root, isolated):
        name = path.relative_to(root).as_posix()
        body, approved = reviewed_links(name, path.read_text(encoding="utf-8"), eligible)
        text = normalized(name + "\n" + body)
        if any(k in text for k in tokens) or any(k in text for k in titles):
            raise ValueError("Restricted paper in / 发现隔离论文 " + name)
        count += 1
        reviewed += approved
    return {"protected": len(identities), "titles": len(titles), "transfer": len(extra),
            "files": count, "approved_links": reviewed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("metadata", type=Path, nargs="*")
    parser.add_argument("--isolated-count", type=int, help="Check all files in an isolated release tree / 核查隔离发行目录所有文件")
    args = parser.parse_args()
    path = args.database.resolve()
    extra = {}
    if len(args.metadata) == 3:
        approved = read(Path("knowledge/runtime_cases.json"))["papers"]
        extra = transfer_blocked(*args.metadata, {r["doi"] for r in approved})
    elif args.metadata:
        parser.error("Supply plan, freeze and catalog together / 需同时给出分组、冻结和目录")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        result = quarantine_check(db, Path.cwd(), extra, isolated=args.isolated_count is not None)
        if args.isolated_count is not None and result["files"] != args.isolated_count:
            parser.error("Incomplete isolation check / 隔离核查文件数不一致")
        print("Local isolation / 本机隔离", result)
