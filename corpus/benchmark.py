"""Exercise the complete offline workflow on isolated fixtures. / 用独立模拟资料测试整条流程。"""
import hashlib
import json
import tempfile
import time
import shutil
from contextlib import closing
from pathlib import Path

from .disciplines import lookup
from .extract import extract
from .issues import import_rows, prepare
from .review import batch
from .reports import report
from .scan import allocate, scan
from .store import Library, encode


def require(truth, label):
    if not truth:
        raise ValueError(label)


def pdf(text, count=1):
    """Searchable fixtures with equally sized pages. / 生成带可检索文本的多页样本。"""
    def content(section):
        body = "BT /F1 11 Tf 25 750 Td 14 TL " + " ".join(
            "(" + line + ") Tj T*" for line in section.splitlines()) + " ET"
        return f"<< /Length {len(body)} >>\nstream\n{body}\nendstream"

    kids = " ".join(f"{n+6} 0 R" for n in range(count))
    filler = "\n".join(f"The synthetic table has one record for each item. Reference row {n+1}."
                       for n in range(20 if count > 1 else 0))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{kids}] /Count {count} >>",
               content(text + "\n" + filler), content(filler),
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for n in range(count):
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents " +
                       ("4" if n else "3") + " 0 R /Resources << /Font << /F1 5 0 R >> >> >>")
    data = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, s in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{i} 0 obj\n{s}\nendobj\n".encode("ascii"))
    offset = len(data)
    data.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for n in offsets:
        data.extend(f"{n:010} 00000 n \n".encode("ascii"))
    data.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{offset}\n%%EOF\n".encode("ascii"))
    return bytes(data)


def fixture(folder, n, use_pdf=False, pages=(1, 1)):
    key = "10.9999/synthetic-" + str(n)
    root = folder / "materials" / "by_doi" / key.replace("/", "_")
    root.mkdir(parents=True)
    title = "Synthetic peer review record " + str(n)
    metadata = {"doi": key, "title": title, "journal": "Synthetic " + str(n % 21),
                "article_type": ("Article", "Analysis", "Review")[n % 3], "files": []}
    text = title + "\nVersion 0:\nReviewer #2:\n1. Please clarify the denominator.\nResponse: We reported the total.\n"
    for role, content, count in [("publication", key + "\n" + title + "\nResults show the total.", pages[0]),
                                 ("peer_review", text, pages[1])]:
        name = role + (".pdf" if use_pdf else ".txt")
        data = pdf(content, count) if use_pdf else content.encode()
        metadata["files"].append({"path": name, "role": role, "sha256": hashlib.sha256(data).hexdigest(),
                                  "bytes": len(data), "pages": count})
        (root / name).write_bytes(data)
    (root / "metadata.json").write_text(encode(metadata), encoding="utf-8")
    return metadata


def annotated(key, review, paper, index=1):
    return {"id": f"example-{index}", "doi": key, "title": "Synthetic denominator check",
            "topic": "C", "reviewed": True, "claim": "A rate has a known denominator",
            "first_check": "Find the total", "possible_concern": "Unclear denominator",
            "strategies": ["clarify"], "remaining": "Follow-up unknown", "events": [
                {"kind": "comment", "speaker": "R2", "round": "Version 0", "role": "peer_review",
                 "sha256": review, "pages": "1", "phrase": "clarify the denominator", "summary": "Specify denominator"},
                {"kind": "response", "speaker": "author", "role": "peer_review",
                 "sha256": review, "pages": "1", "phrase": "reported the total", "summary": "Reported total"},
                {"kind": "publication", "speaker": "paper", "role": "publication",
                 "sha256": paper, "pages": "1", "phrase": "Results show the total", "summary": "Located total"}]}


def simulated_rows(lib):
    for r in lib.db.execute("""SELECT doi,max(CASE WHEN role='peer_review' THEN sha256 END),
                     max(CASE WHEN role='publication' THEN sha256 END) FROM active_docs GROUP BY doi"""):
        yield annotated(*r)


def run(count, use_pdf=True, pages=(1, 1)):
    require(count > 0, "Positive count / 请输入正数")
    require(len(pages) == 2 and min(pages) >= 1 and (use_pdf or sum(pages) == 2), "Invalid pages / 页数错误")
    measurements = {"synthetic": True, "papers": count, "format": "pdf" if use_pdf else "txt",
                    "pages_per_pair": list(pages), "pages": count * sum(pages)}
    prior = time.monotonic()

    def mark(stage):
        nonlocal prior
        now = time.monotonic()
        measurements[stage + "_s"] = round(now-prior, 3)
        prior = now
        print(stage, measurements[stage + "_s"], flush=True)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        inbox = root / "inbox"
        require(shutil.disk_usage(root).free > count * (sum(pages)*12500 + 45000), "Free space / 可用磁盘空间不足")
        for n in range(count):
            fixture(inbox, n, use_pdf, pages)
        with (inbox / "catalog.csv").open("w", encoding="utf-8") as table:
            table.write("doi,disciplines\n")
            for n in range(count):
                tags = ("医学;medicine;计算机科学", "agriculture", "药学;工程", "")[n % 4]
                table.write(f"10.9999/synthetic-{n},{tags}\n")
        mark("generate")
        with closing(Library(root, root / "work", inbox)) as lib:
            result = scan(lib)
            require(result["papers"] == count and result["hashed"] == count*2 and result["notices"] == 0, result)
            mark("scan")
            split = allocate(lib, "fixed-fixture", 20)
            dev = split.get("development", 0)
            require(sum(split.values()) == count, split)
            measurements.update(split)
            mark("allocate")
            first = extract(lib, min(17, max(1, dev)))
            second = extract(lib)
            require(first.get("succeeded", 0)+second.get("succeeded", 0) == 2*dev and not extract(lib), "resume")
            mark("extract")
            prepare(lib)
            preview = batch(lib, 10)
            require(preview["count"] == min(10, dev), preview)
            mark("packet")
            add = import_rows(lib, simulated_rows(lib))
            require(add.get("added", 0) == dev, add)
            mark("annotate")
            summary = report(lib)
            require(summary["totals"]["issues"] == dev and summary["coverage"]["both"] == count, summary["coverage"])
            require(summary["candidate_links"] == dev, "candidate count")
            exported = lookup.read_catalog(lib.work / "reports/inventory.csv")
            require(len(exported) == count and summary["unlabelled"] == len(lookup.select(
                exported, unlabelled=True)) == count // 4, "missing disciplines")
            both = lookup.select(exported, ("medicine", "计算机科学"))
            require(len(both) == (count+3)//4 and summary["labelled"] == count - count//4, "overlapping labels")
            labels = list(map(tuple, lib.db.execute("SELECT * FROM paper_disciplines ORDER BY doi,tag")))
            require(len(labels) == sum(len(p["disciplines"]) for p in exported), "discipline deduplication")
            measurements.update(labelled=summary["labelled"], unlabelled=summary["unlabelled"],
                                medicine_and_computing=len(both), tags=len(labels))
            mark("report")
            result = scan(lib)
            require(result["cache_hits"] == count*2 and not extract(lib), result)
            require(labels == list(map(tuple, lib.db.execute("SELECT * FROM paper_disciplines ORDER BY doi,tag"))),
                    "labels changed on rescan")
            require(not allocate(lib, "fixed-fixture", 20), "repeat assignment")
            require(import_rows(lib, simulated_rows(lib)).get("unchanged", 0) == dev, "issue deduplication")
            require(lib.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "sqlite")
            require(lib.db.execute("SELECT count(*) FROM pages").fetchone()[0] == sum(pages)*dev, "isolation")
            require(not lib.db.execute("""SELECT 1 FROM documents d JOIN papers p USING(doi)
                      JOIN extracted x USING(sha256) WHERE p.cohort!='development' LIMIT 1""").fetchone(), "holdout")
            require(not batch(lib, 10)["count"], "reviewed queue")
            require(lib.db.execute("SELECT count(*) FROM current_events").fetchone()[0] == 3*dev, "event count")
            measurements.update(files=count*2, cached=result["cache_hits"], extracted=dev*2, issues=dev,
                                evidence=dev*3, sqlite_bytes=lib.path.stat().st_size, extracted_pages=sum(pages)*dev,
                                viewer_bytes=(lib.work / "reports/cases.html").stat().st_size)
            mark("repeat")
    return measurements


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--papers", type=int, default=5000)
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--pages", type=int, nargs=2, default=(1, 1), metavar=("PAPER", "REVIEW"))
    args = parser.parse_args()
    print(json.dumps(run(args.papers, not args.text, args.pages), indent=2))
