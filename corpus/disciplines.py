"""Share the portable vocabulary and retain the basis for each label. / 共用学科词表，保留标注依据。"""
import importlib.util
from collections import defaultdict
from pathlib import Path

from .store import doi, safe

# The installed skill has no dependency on the private database or the development checkout.
# 安装包可独立运行。语料工具只从项目内固定路径读取同一套归一化规则。
_path = Path(__file__).resolve().parents[1] / "academic-response/scripts/case_lookup.py"
_spec = importlib.util.spec_from_file_location("case_lookup", _path)
lookup = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lookup)

PRIORITY = ("manual", "source", "inferred", "provisional")
ALIASES = {"人工确认": "manual", "来源自带": "source", "模型推断": "inferred", "试标": "provisional"}


def collect(inv, k, raw, where, *, local=False):
    """Only the separate local annotation file can confer manual status."""
    try:
        tags = lookup.from_fields(raw)
    except ValueError:
        inv.flag(k, where, "invalid_discipline")
        return
    if not tags:
        if local:
            inv.flag(k, where, "empty_discipline")
        return
    basis = lookup.key(str(raw.get("discipline_basis") or raw.get("学科依据") or "source"))
    basis = ALIASES.get(basis, basis)
    if basis not in PRIORITY or local and basis == "source":
        inv.flag(k, where, "invalid_discipline_basis")
        return
    if basis == "manual" and not local:
        inv.flag(k, where, "external_manual_label")
        basis = "source"
    inv.labels[k].append((basis, str(where), tags))


def resolve(inv, catalogue):
    """A manual row lists the complete set. Conflicting manual rows stop the scan before replacement."""
    path = safe(inv.lib.work, "disciplines.csv")
    if path.is_file():
        seen = {}
        for n, row in enumerate(catalogue(path), 1):
            where = "disciplines.csv#" + str(n)
            try:
                k = doi(row.get("doi") or row.get("论文doi") or row.get("article_doi"))
            except ValueError:
                inv.flag("", where, "invalid_doi")
                continue
            if k not in inv.papers:
                inv.flag(k, where, "unmatched_discipline_doi")
                continue
            prior = len(inv.labels[k])
            collect(inv, k, row, where, local=True)
            if len(inv.labels[k]) == prior:
                continue
            basis, _, tags = inv.labels[k][-1]
            keys = {lookup.key(t) for t in tags}
            if basis == "manual" and seen.setdefault(k, keys) != keys:
                raise ValueError("Conflicting manual labels / 人工学科标注冲突 " + where)
    rows = []
    for k, claims in inv.labels.items():
        if not claims:
            continue
        best = min((b for b, _, _ in claims), key=PRIORITY.index)
        selected = set()
        for basis, where, tags in claims:
            for tag in tags:
                use = basis == best and lookup.key(tag) not in selected
                if use:
                    selected.add(lookup.key(tag))
                rows.append((k, tag, basis, where, int(use)))
    return rows


def fields(db, only=None):
    """Fetch all labels once for reports or just one DOI for a packet."""
    result = defaultdict(lambda: {"disciplines": [], "discipline_basis": "unlabelled"})
    sql = "SELECT doi,tag,basis FROM paper_disciplines WHERE selected=1"
    if only:
        sql += " AND doi=?"
    for k, tag, basis in db.execute(sql + " ORDER BY doi,tag", (only,) if only else ()):
        result[k]["disciplines"].append(tag)
        result[k]["discipline_basis"] = basis
    return result
