"""Locate candidate reply text in published papers in an assigned development group only.
定向查找已分配开发材料中的答复与发表版文字位置。只作阅读线索，不发布文件。
"""
import argparse
import csv
import os
from pathlib import Path
from collections import Counter

from .linkage import header_type, proposed_spans
from .pairing import LABELS, check_only, checked_screen, locate, save_inventory
from .review_links import attach_publication, build
from .transfer import ROOT, NOTE, allowed_records, pdf_text, printed_doi, read, require, save, source

FIELDS = ("ordinal", "doi", "header", "classification", "pages", "layout", "candidates",
          "with_publication_lead", "unique_spans", "state", "indexed_papers", "units", "reply_units",
          "publication_units", "attributed_pending", "low_text_units")


def _analyze(batch, folder, output, row):
    """Record attempts before any publication reads. Recompute positions from the screened text."""
    name = "%04d.json" % row["ordinal"]
    values = {"ordinal": row["ordinal"], "doi": row["doi"], "stage": "candidate_only",
              "group": row["group"], "files": row["files"], "links": [], "with_publication_lead": 0,
              "unique_spans": 0, "candidates": 0}
    item = checked_screen(row, folder / "screen" / name)
    if item["status"] != "screened":
        return dict(values, state=item["status"])
    review_type = "paragraph" if row["files"]["peer_review"][0].endswith(".docx") else "page"
    require(review_type == item["unit"], "Screen units do not match input type")
    source(batch, row, "peer_review")
    save(output / "contacts" / name, {k: values[k] for k in ("ordinal", "doi", "group")})
    src, index = build(item["text"])
    try:
        publication = source(batch, row, "publication")
        require(publication.suffix == ".pdf", "Full paper check needs a PDF / 正式稿须为 PDF")
        try:
            count, pages = pdf_text(publication)
        except Exception as error:
            values.update(state="publication_read_failed", exception=type(error).__name__)
            return values
        if (not pages or count != item.get("publication_pages") or count != len(pages)
                or not printed_doi(pages[0], row["doi"])):
            values.update(state="check_paper_identity")
            return values
        attach_publication(src, index, pages)
    finally:
        values.update(save_inventory(output, row, item, index))
    style, _, links = locate(item["text"])
    header, classification = header_type(pages, row.get("article_type", ""))
    spans = proposed_spans(item["text"], pages, links) if links else []
    results = [dict(pair, rank=i, publication_spans=proposals)
               for i, (pair, proposals) in enumerate(zip(links, spans), 1) if proposals]
    return dict(values, state="searched", header=header, classification=classification, layout=style,
                pages=count, candidates=len(links), links=results, with_publication_lead=len(results),
                unique_spans=sum(len(j["publication_spans"]) for j in results))


def run(local, folder, freeze, owner, output, limit=None):
    local, folder, output = local.resolve(), folder.absolute(), output.absolute()
    require(local in folder.parents and folder.resolve() == folder and local / "inbox" not in folder.parents and
            folder != local / "inbox" and output.parent == folder and output.resolve() == output and
            not output.exists(), "Choose a new folder under the private workspace")
    require(limit is None or type(limit) is int and limit > 0, "Positive limit required")
    plan, lock = read(folder / "plan.json"), read(freeze)
    rows = allowed_records(plan, lock, owner)
    excluded = check_only(folder, rows, owner)
    labels = {r["doi"]: r.get("review_label") for r in lock["records"]}
    batch = local / "inbox" / lock["batch"]
    require(batch.resolve() == batch and batch.parent == local / "inbox", "Unexpected batch")
    output.mkdir(mode=0o700)
    counts = Counter()
    with (output / "publication-check.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows[:limit]:
            if labels[row["doi"]] not in LABELS:
                result = dict(ordinal=row["ordinal"], doi=row["doi"], state="locked_warning")
            elif row["ordinal"] in excluded:
                result = dict(ordinal=row["ordinal"], doi=row["doi"], state="check_only")
            else:
                result = _analyze(batch, folder, output, row)
                save(output / ("%04d.json" % row["ordinal"]), result)
            counts[result["state"]] += 1
            counts["linked_papers"] += bool(result.get("links"))
            for key in ("candidates", "with_publication_lead", "unique_spans", "indexed_papers", "units",
                        "reply_units", "publication_units", "attributed_pending", "low_text_units"):
                counts[key] += result.get(key, 0)
            writer.writerow(result)
    summary = dict(counts=counts, assigned=len(rows), considered=len(rows[:limit]), acceptance=NOTE,
                   purpose="Locate shared wording only. No automatic judgement. / 只定位重合措辞，不判定回应充分。")
    save(output / "counts.json", summary)
    return summary


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, default=ROOT / "corpus-local")
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--owner", choices=("skill", "collection"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    print(run(**vars(parser.parse_args())))
