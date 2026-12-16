"""Read a dated transfer separately from the legacy library. / 分开处理新移入批次和历史研究库。"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("publication", "peer_review")
HELD = {"validation", "test", "followup", "holdout"}
NOTE = "Paths and sizes only. No byte-for-byte verification. / 仅按路径与大小验收，不等于逐字节验证。"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def key(s):
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFKC", s).casefold())


def unique(rows):
    out = {}
    for r in rows:
        doi = r["doi"].strip().lower()
        require(doi and doi.startswith("10.") and doi not in out, "Check duplicate or missing DOI")
        out[doi] = r
    return out


def printed_doi(text, doi):
    """Tolerate PDF line breaks at DOI separators, but reject prefixes, suffixes and near matches."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("\xad", "")
    pieces = re.split(r"([./-])", doi.casefold())
    literal = r"\s*".join(map(re.escape, pieces))
    return bool(re.search(r"(?<![\w.])" + literal + r"(?![\w/-]|\.[\w])", text))


def workbook(path):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        result = []
        for sheet in ("本地语料", "待复核", "原表未到"):
            source = book[sheet].iter_rows(min_row=7, values_only=True)
            fields = next(source)
            require(fields.count("DOI") == 1, sheet)
            data = []
            for values in source:
                row = dict(zip(fields, values))
                if not row.get("DOI"):
                    continue
                data.append(dict(row, doi=row["DOI"]))
            result.append(unique(data))
        return result
    finally:
        book.close()


def allocate(groups):
    """Within journals take the midpoints of five-paper blocks. Freeze before text inspection."""
    test = set()
    for _, records in sorted(groups.items()):
        ids = sorted(records)
        n = len(ids)
        k = (n + 2) // 5
        for j in range(k):
            test.add(ids[(2*j+1)*n//(2*k)][1])
    return test


def separate(batch, baseline, prior, alerts, start, end):
    names = defaultdict(set)
    for records in (baseline, batch):
        for doi, r in records.items():
            for field in ("title", "pmcid", "family", "parent_doi", "family_doi", "version_of"):
                v = key(r.get(field) or "")
                if v and (field != "title" or len(v) >= 16):
                    names[(field if field in ("title", "pmcid") else "family", v)].add(doi)
            names["family", key(doi)].add(doi)
    collisions = set().union(*(s for s in names.values() if len(s) > 1))
    groups = defaultdict(list)
    decisions = {}
    for doi, r in batch.items():
        past = baseline.get(doi, {})
        old = past.get("cohort", "unassigned")
        note = alerts.get(doi, {}).get("reason", "")
        when = r["published_online"]
        if "正文格式异常" in note or r.get("abnormal"):
            label = "unusable_paper"
        elif doi in collisions or past.get("blocked") == "1":
            label = "identity_check"
        elif old in HELD:
            label = "legacy_reserved"
        elif doi in prior:
            require(old == "development", "Check development reservation")
            label = "previous_development"
        elif old != "unassigned":
            label = "previous_exposure"
        elif not when or "日期" in note or not start <= date.fromisoformat(when) <= end:
            label = "date_check"
        else:
            groups[r["journal"]].append((when, doi))
            label = "development"
        decisions[doi] = label
    for doi in allocate(groups):
        decisions[doi] = "reserved"
    return decisions


def plan(args):
    local = args.local.resolve()
    folder = local / "00_语料索引"
    batch = (local / "inbox" / args.batch).resolve()
    require(batch.parent == local / "inbox", "Unexpected batch")
    catalog = unique(table(batch / "catalog.csv"))
    previous = unique(table(local / "reports/inventory.csv"))
    alerts = unique(table(folder / "数据/待复核.csv"))
    listed, pending, missing = workbook(folder / "语料清单.xlsx")
    require(listed.keys() == catalog.keys() and pending.keys() == alerts.keys(), "Workbook scope differs")
    require(set(previous) - set(catalog) == set(missing) and not missing.keys() & listed.keys(), "Check missing list")
    prior = {p["doi"]: p["code"] for p in read(ROOT / "knowledge/cases.json")["papers"]}
    files = {}
    for f in table(folder / "数据/文件路径.csv"):
        k = (f["doi"], f["role"])
        require(k not in files and k[1] in ROLES, "Invalid listed path or repeated role")
        files[k] = f
    require(len(files) == 2 * len(catalog), "Review expected pairs")
    for doi, entry in catalog.items():
        w = listed[doi]
        require(w["期刊"] == entry["journal"] and w["原表对照"] == entry["source_group"] and
                w["文章名称"] == entry["title"], "Workbook metadata issue " + doi)
        if w["配对情况"] != "已配对":
            entry["abnormal"] = True
        for kind in ROLES:
            f = files[doi, kind]
            p = batch / entry[kind + "_path"]
            require(p.resolve() == p and p.parent.parent == batch / "by_doi" and
                    p == ROOT / f["project_path"] and p.parent.name.lower() == doi.replace("/", "_") and
                    p.name in (kind + ".pdf", kind + ".docx") and p.is_file() and
                    p.stat().st_size == int(f["bytes"]) == int(entry[kind + "_bytes"]) > 0,
                    "Unexpected relative path or size " + doi)
    where = separate(catalog, previous, prior, alerts, args.start, args.end)
    records = []
    for n, (doi, r) in enumerate(sorted(catalog.items()), 1):
        row = {k: r[k] for k in ("title", "journal", "published_online", "article_type", "source_group", "note")}
        row.update(doi=doi, group=where[doi], ordinal=n, prior=prior.get(doi, ""))
        row["files"] = {kind: [r[kind + "_path"], int(r[kind + "_bytes"])] for kind in ROLES}
        records.append(row)
    summary = dict(pairs=len(catalog), not_in_batch=len(missing), additions=len(set(catalog)-set(previous)),
                   alerts=len(alerts), groups=dict(Counter(where.values())), batch=args.batch,
                   start=args.start.isoformat(), end=args.end.isoformat(), acceptance=NOTE)
    save(args.out / "plan.json", dict(summary=summary, records=records))
    print(json.dumps(summary, ensure_ascii=False))


def source(batch, row, role):
    require(role in ROLES and isinstance(row["files"].get(role), list) and len(row["files"][role]) == 2,
            "Invalid expected role or path")
    rel, size = row["files"][role]
    require(type(size) is int and size > 0 and isinstance(rel, str) and not Path(rel).is_absolute(),
            "Invalid expected path or size")
    path = batch / rel
    require(path.resolve() == path and path.parent.parent == batch / "by_doi" and
            path.parent.name.lower() == row["doi"].replace("/", "_") and
            path.name in (role + ".pdf", role + ".docx") and path.is_file() and
            path.stat().st_size == size, "Source path or size changed")
    return path


def separate_workspace(work, inbox):
    """Avoid running the historical writer against a paired transfer, even via a child path."""
    for path in (work.resolve(), inbox.resolve()):
        for root in (path, *path.parents):
            if ((root / "00_语料索引" / "语料清单.xlsx").is_file()
                    or (root / "plan.json").is_file() and (root / "coordination").is_dir()
                    or (root / "catalog.csv").is_file() and (root / "by_doi").is_dir()):
                raise ValueError("Use corpus.transfer in a separate workspace / 该目录使用独立的移库与冻结流程")
    if inbox.exists() and any((f.parent / "by_doi").is_dir() for f in inbox.glob("*/catalog.csv")):
        raise ValueError("Use corpus.transfer for dated batches / 转入批次须按分组处理")


def check_paths(local, folder):
    """Inspect only manifest identity, paths and file sizes. No assignment or content access."""
    plan_data = read(folder / "plan.json")
    base = local.resolve() / "inbox"
    batch = base / plan_data["summary"]["batch"]
    require(batch.parent == base and batch.resolve() == batch, "Unexpected batch")
    rows = unique(plan_data["records"])
    require(rows and len(rows) == plan_data["summary"]["pairs"], "Incomplete manifest")
    listed = set()
    for doi, row in rows.items():
        require(row["doi"] == doi and set(row["files"]) == set(ROLES), "Check DOI and file roles")
        for role in ROLES:
            p = source(batch, row, role)
            require(p not in listed, "Repeated path")
            listed.add(p)
    return dict(pairs=len(rows), listed_paths=len(listed), acceptance=NOTE,
                scope="Listed paths only. No directory discovery. / 仅检查清单条目，不清点额外文件。")


def pdf_text(path, first=False):
    import pypdfium2 as pdf
    with pdf.PdfDocument(path) as document:
        count = len(document)
        pages = []
        for i in range(min(1, count) if first else count):
            page = document[i]
            try:
                text = page.get_textpage()
                try:
                    pages.append(text.get_text_bounded().replace("\r\n", "\n").replace("\r", "\n"))
                finally:
                    text.close()
            finally:
                page.close()
        return count, pages


def extract_one(job):
    batch, path, row = job
    info = {"doi": row["doi"], "ordinal": row["ordinal"], "group": row["group"], "files": row["files"]}
    # Record the attempt before even opening the first page. Do not send raw text to the parent process.
    save(path.parent.parent / "contacts" / path.name, {k: info[k] for k in ("doi", "ordinal", "group")})
    try:
        article = source(batch, row, "publication")
        review = source(batch, row, "peer_review")
        pages, first = pdf_text(article, True)
        info.update(publication_pages=pages, first_page_chars=len(first[0].strip()),
                    doi_on_first_page=printed_doi(first[0], row["doi"]))
        if not info["doi_on_first_page"]:
            info["status"] = "check_paper_identity"
        else:
            if review.suffix == ".docx":
                sys.path.insert(0, str(ROOT / "academic-response/scripts"))
                from docx_evidence import inspect
                content = inspect(review)
                blocks = [r["text"] for r in content["matches"]]
                info.update(unit="paragraph", warnings=content["warnings"])
            else:
                _, blocks = pdf_text(review)
                info.update(unit="page")
            chars = sum(len(x.strip()) for x in blocks)
            info.update(units=len(blocks), review_chars=chars, status="screened" if chars >= 500 else "low_text")
            if info["status"] == "screened":
                info["text"] = blocks
    except Exception as exc:
        info.update(status="failed", exception=type(exc).__name__)
    temp = path.with_suffix(".part")
    save(temp, info)
    temp.replace(path)
    return info["status"]


def allowed_records(plan_data, frozen, owner):
    """Use one explicit, exhaustive two-party roster. Silence never counts as approval."""
    require(frozen.get("state") == "jointly_frozen" and frozen.get("batch") == plan_data["summary"]["batch"]
            and isinstance(frozen.get("approvals"), dict) and set(frozen["approvals"]) == {"collection", "skill"}
            and all(v is True for v in frozen["approvals"].values()),
            "Joint freeze required / 待双方冻结，禁止读取原件")
    require(owner in ("skill", "collection"), "Specify the assigned reader")
    roster = unique(frozen["records"])
    planned = unique(plan_data["records"])
    require(roster.keys() == planned.keys(), "The roster must cover the whole batch")
    selected = []
    seen = set()
    for doi, row in planned.items():
        entry = roster[doi]
        number = row.get("ordinal")
        require(entry["doi"] == row["doi"] == doi and type(number) is int and number > 0 and number not in seen and
                type(entry.get("ordinal")) is int and entry["ordinal"] == number and
                entry.get("group") == row["group"], "Ordinal or original group changed")
        seen.add(number)
        require(entry.get("use") in ("quarantine", "reserved", "development", "excluded"),
                "Unknown roster state")
        if entry["use"] != "development":
            continue
        require(row["group"] == "development"
                and entry.get("owner") in ("collection", "skill")
                and entry.get("reserved_by") == [] and entry.get("reserve_condition", "none") == "none"
                and entry.get("strict_unseen", False) is False and not row.get("prior")
                and str(entry.get("holdout_read_permission", 0)) == "0",
                "Conflicting allocation / 分配与保留名单冲突")
        if entry["owner"] == owner:
            selected.append(row)
    return selected


def run(args):
    require(args.freeze and args.owner, "Joint freeze required / 待双方冻结，禁止读取原件")
    plan_data = read(args.out / "plan.json")
    selected = allowed_records(plan_data, read(args.freeze), args.owner)
    for name in ("contacts", "screen"):
        path = args.out / name
        require(path.resolve() == path, "Redirected working directory")
    batch = args.local.resolve() / "inbox" / plan_data["summary"]["batch"]
    require(batch.parent == args.local.resolve() / "inbox" and batch.resolve() == batch, "Unexpected batch")
    jobs = []
    for r in selected:
        path = args.out / "screen" / ("%04d.json" % r["ordinal"])
        if path.exists() or (args.out / "contacts" / path.name).exists():
            continue
        jobs.append((batch, path, r))
    jobs = jobs[:args.limit] if args.limit else jobs
    totals = Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for n, status in enumerate(pool.map(extract_one, jobs), 1):
            totals[status] += 1
            if n % 100 == 0:
                print(n, dict(totals), flush=True)
    print("New results only", dict(totals), NOTE)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "screen", "check"])
    parser.add_argument("--local", type=Path, default=ROOT / "corpus-local")
    parser.add_argument("--batch")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--freeze", type=Path, help="Explicit, joint metadata-only roster / 双方共同冻结的分组名单")
    parser.add_argument("--owner", choices=("skill", "collection"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    require(args.limit is None or args.limit > 0, "Positive limit required")
    args.out = args.out.resolve()
    require(args.local.resolve() in args.out.parents and args.local.resolve() / "inbox" not in args.out.parents
            and args.out != args.local.resolve() / "inbox", "Use a separate private output directory")
    if args.action == "plan":
        require(args.batch and args.start and args.end and args.start <= args.end, "Supply batch and date range")
        plan(args)
    elif args.action == "check":
        require(not any((args.limit, args.owner, args.freeze, args.batch, args.start, args.end)),
                "Path check uses the complete plan only / 路径检查只用整批原清单")
        print(json.dumps(check_paths(args.local, args.out), ensure_ascii=False))
    else:
        run(args)


if __name__ == "__main__":
    main()
