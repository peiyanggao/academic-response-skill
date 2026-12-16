"""Offline corpus workflow. / 本地语料管理。"""
import argparse
from urllib.parse import quote
import json
import os
import sqlite3
import sys
from contextlib import closing
from collections import Counter
from pathlib import Path

from .extract import PARSER, extract
from .guard import quarantine_check
from .issues import import_legacy, import_rows, preflight, prepare, read_jsonl
from .reports import csvfile, report, jsonfile
from .review import batch, packet
from .scan import allocate, scan
from .store import Library, doi, safe, sha
from .transfer import separate_workspace


def verify(lib):
    """Read only path/size and DOI grouping metadata, never material text or cached content IDs."""
    db = lib.db
    if db.execute("SELECT 1 FROM papers WHERE blocked=0 GROUP BY family HAVING count(DISTINCT cohort)>1").fetchone():
        raise ValueError("Family overlap / 关联论文跨组")
    checked = set()
    for row in db.execute("SELECT origin,path,bytes FROM documents WHERE status='ok'"):
        path = lib.path_for(row["origin"], row["path"])
        if path in checked or not path.is_file() or path.stat().st_size != row["bytes"]:
            raise ValueError("Missing, repeated or resized file / 路径缺失、重复或大小有变 " + row["path"])
        checked.add(path)
    count = db.execute("""SELECT count(*) FROM issues i JOIN papers p USING(doi)
                          WHERE p.cohort='development' AND p.blocked=0""").fetchone()[0]
    return {"registered_development_issues": count, "checked_paths": len(checked),
            "scope": "Paths and sizes only. No byte-for-byte verification. / 仅核对路径与大小，不等于逐字节验证。",
            **quarantine_check(db, lib.root)}


def cli():
    parser = argparse.ArgumentParser(prog="python3 -m corpus", description=__doc__)
    parser.add_argument("--work", type=Path, help="Local database and reports / 本地数据库与报告目录")
    parser.add_argument("--inbox", type=Path, help="Unpacked transfer root / 解压后的转入目录")
    cmds = parser.add_subparsers(dest="action", required=True)
    for cmd, label in (("run", "Update inventory, extract assigned documents and report / 更新清单、提取开发材料并汇总"),
                       ("scan", "Refresh inventory, preserve existing groups / 清点文件并保留分组")):
        sub = cmds.add_parser(cmd, help=label)
        sub.add_argument("--rehash", action="store_true", help="Skip fingerprint cache / 强制重新校验")
        sub.add_argument("--register", type=Path, help="Historical DOI register / 既往 DOI 对照表")
        if cmd == "run":
            sub.add_argument("--limit", type=int, help="Maximum documents to extract / 本次最多提取文件数")
    split = cmds.add_parser("split", help="Assign eligible new families once / 为新增论文固定分组")
    split.add_argument("--seed", required=True)
    split.add_argument("--holdout", type=int, required=True, metavar="PERCENT")
    ex = cmds.add_parser("extract", help="Resume document extraction / 继续提取")
    ex.add_argument("--limit", type=int)
    one = cmds.add_parser("packet", help="Inspect one development paper / 查看单篇开发材料")
    one.add_argument("doi")
    one.add_argument("--text", action="store_true", help="Include local page text / 包含本地逐页文本")
    group = cmds.add_parser("batch", help="Export development review packets / 按批导出待复核材料")
    group.add_argument("--limit", type=int, default=25, help="Papers per batch / 每批论文数")
    group.add_argument("--after", default="", help="Start after this DOI / 从此 DOI 之后继续")
    group.add_argument("--include-reviewed", action="store_true", help="Include papers with issues / 也导出已有争议的论文")
    group.add_argument("--text", action="store_true", help="Include local page text / 包含本地逐页文本")
    commands = (("seed", "Validate and load the curated collection / 导入精选案例"),
                ("report", "Refresh local reports / 生成本地报告"),
                ("verify", "Check registered paths, sizes and groups / 核对登记路径、大小与分组"))
    for cmd, label in commands:
        cmds.add_parser(cmd, help=label)
    add = cmds.add_parser("import-issues", help="Import checked JSONL / 导入复核过的争议")
    add.add_argument("file", type=Path)
    add.add_argument("--update", action="store_true", help="Retain previous record and accept correction / 留存旧记录并接受更正")
    add.add_argument("--check", action="store_true", help="Report all errors without importing / 只预检所有行并列出问题")
    return parser.parse_args()


def main():
    args = cli()
    root = Path(__file__).resolve().parents[1]
    os.umask(0o077)
    work = args.work or root / "corpus-local"
    inbox = args.inbox or work / "inbox"
    separate_workspace(work, inbox)
    if args.inbox is None and not inbox.exists():
        inbox.mkdir(parents=True)
    if args.action not in ("scan", "run") and not (work / "library.sqlite3").is_file():
        raise ValueError("Run scan first / 请先清点")
    with closing(Library(root, work, inbox)) as lib:
        if args.action not in ("scan", "run"):
            if not lib.state("scan"):
                raise ValueError("Run scan first / 请先清点")
            if lib.state("inbox") != str(lib.inbox):
                if args.inbox:
                    raise ValueError("Inbox changed / 转入目录已更改")
                lib.inbox = Path(lib.state("inbox"))
        info = {}
        if args.action in ("run", "scan"):
            info["scan"] = scan(lib, args.register, args.rehash)
        if args.action == "split":
            info["assigned"] = allocate(lib, args.seed, args.holdout)
        if args.action in ("run", "extract"):
            info["extraction"] = extract(lib, args.limit)
        src = root / "knowledge/cases.json"
        if args.action == "seed" or (args.action == "run" and src.is_file() and lib.state("seeded") != sha(src)):
            if args.action == "seed" or ready(lib):
                info["curated"] = import_legacy(lib)
            else:
                info["curated"] = "waiting_for_local_sources"
        if args.action == "import-issues":
            if args.check:
                target = safe(lib.work, "reports/check-issues.csv")
                if args.file.resolve() == target:
                    raise ValueError("Keep input separate from the validation log / 输入应与核对记录分开")
                counts = Counter()

                def results():
                    for r in preflight(lib, args.file, update=args.update):
                        counts[r[3]] += 1
                        yield r
                csvfile(target, ("line", "doi", "id", "would_be", "events", "reason"), results())
                print(json.dumps({"preview": dict(counts), "path": str(target)}, ensure_ascii=False, indent=2))
                if counts["invalid"] or not counts:
                    sys.exit(1)
                return
            info["reviewed"] = import_rows(lib, read_jsonl(args.file), update=args.update)
        if args.action == "verify":
            info["verification"] = verify(lib)
        elif args.action == "batch":
            prepare(lib)
            info["batch"] = batch(lib, args.limit, args.after, args.text, args.include_reviewed)
        elif args.action == "packet":
            key = doi(args.doi)
            name = quote(key, safe="") + ("-text" if args.text else "") + ".json"
            path = safe(lib.work, "packets/" + name)
            jsonfile(path, packet(lib, key, include_text=args.text))
            info["packet"] = str(path)
        else:
            summary = report(lib)
            info.update(overview=str(lib.work / "reports/overview.md"), articles=summary["articles"],
                        labelled=summary["labelled"], unlabelled=summary["unlabelled"],
                        reviewed_issues=summary["totals"]["issues"], hidden=summary["totals"]["hidden_issues"],
                        failed=summary["failed"], blocked=summary["blocked"])
        print(json.dumps(info, ensure_ascii=False, indent=2))


def ready(lib):
    src = lib.root / "knowledge/cases.json"
    if not src.is_file():
        return False
    seen = set(map(tuple, lib.db.execute("""SELECT a.doi,a.role,a.sha256 FROM active_docs a JOIN extracted x USING(sha256)
                        WHERE x.extractor=? AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=a.sha256)""",
                                         (PARSER,))))
    return all((doi(r["doi"]), role, d["sha256"]) in seen for r in json.loads(src.read_bytes())["papers"]
               for role, d in r["sources"].items())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error, ImportError, KeyError) as error:
        print(f"Corpus / 语料库 — {error}", file=sys.stderr)
        sys.exit(1)
