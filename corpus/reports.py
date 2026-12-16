"""Aggregate only checked development records. / 仅汇总已核对的开发材料。"""
import csv
import json
import re
from collections import Counter, defaultdict

from .disciplines import fields as discipline_fields
from .extract import LOW, PARSER
from .issues import prepare
from .leads import write_leads
from .review import checks, echoes, pairs
from .store import atomic, compact, encode, safe
from .view import write_views

TOPICS = dict(zip("ABCDEFG", ("测量与终点", "对照与比较", "统计与不确定性", "适用范围", "偏倚与因果",
                             "主张边界", "可复核性与呈现")))
FEEDBACK = {"followup": "同人同题追问", "specific": "直接评价", "general": "整轮评价",
            "related": "相关问题", "cross_reviewer": "另一人提问", "unknown": "后续未知"}


def cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def csvfile(path, headers, rows):
    with atomic(path) as stream:
        stream.write("\ufeff")
        writer = csv.writer(stream)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([cell(x) for x in row])


def jsonfile(path, value):
    with atomic(path) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")


def escaped(value):
    return re.sub(r"([\\|<>\[\]*_`])", r"\\\1", " ".join(str(value).split()))


def compare_transfer(db, out):
    """Keep the pre-transfer baseline fixed across rescans. / 每次重跑都与转入前的同一份清单对照。"""
    baseline = {k: {tuple(i) for i in json.loads(s)} for k, s in db.execute("SELECT * FROM baseline")}
    existing = defaultdict(set)
    incoming = defaultdict(set)
    invalid = Counter()
    for origin, k, role, digest, status in db.execute("SELECT origin,doi,role,sha256,status FROM documents"):
        if origin == "inbox":
            if status == "ok":
                incoming[k].add((role, digest))
            else:
                invalid[k] += 1
        if status == "ok":
            existing[k].add((role, digest))
    papers = {row[0] for row in db.execute("SELECT doi,sources FROM papers")
              if any(source.startswith("inbox/") for source in json.loads(row[1]))}
    counts = Counter(baseline=len(baseline), in_transfer=len(papers), new_dois=len(papers-set(baseline)),
                     existing_dois=len(papers & set(baseline)), absent_from_transfer=len(set(baseline)-papers))
    rows = []
    for k in sorted(set(baseline) | papers):
        old, new = baseline.get(k, set()), incoming[k]
        new_roles = {x[0] for x in new} - {x[0] for x in old}
        extra = sum(x[0] not in new_roles for x in new-old)
        missing = old - existing[k]
        counts.update({"new_files": len(new-old), "reused_files": len(new & old), "other_versions": extra,
                       "missing_baseline_files": len(missing), "nonpassing_paths": invalid[k]})
        rows.append((k, int(k in baseline), int(k in papers), len(old), len(new), len(new & old), len(new-old),
                     ",".join(sorted(new_roles)), extra, len(missing), invalid[k]))
    csvfile(out / "transfer.csv", ["doi", "in_baseline", "in_transfer", "baseline_files", "transfer_readable",
                                   "same_hash", "new_hash", "new_roles", "different_hash_same_role",
                                   "missing_baseline_files", "nonpassing_paths"], rows)
    return dict(counts)


def aggregate(db, out):
    labels = discipline_fields(db)
    totals = Counter(issues=0, with_response=0, direct=0, events=0, publication_anchors=0)
    grouped = defaultdict(Counter)
    distinct = defaultdict(set)
    outcomes = defaultdict(Counter)
    per_paper = Counter()
    examples = defaultdict(dict)
    query = """SELECT i.*, p.journal, p.article_type,p.published,p.family,p.code,p.study
               FROM current_issues i JOIN papers p USING(doi) ORDER BY i.doi,i.id"""
    with atomic(out / "issues.jsonl") as stream:
        for r in db.execute(query):
            issue = json.loads(r["payload"])
            issue["paper"] = {k: r[k] for k in ("journal", "article_type", "study", "published", "family", "code")}
            issue["paper"].update(labels[r["doi"]])
            stream.write(encode(issue) + "\n")
            topic = r["topic"]
            journal = r["journal"] or "未知期刊"
            article = r["article_type"] or "未知类型"
            if article == "Articles":
                article = "Article"
            actor = "editor" if r["actor"].lower() in ("editor", "编辑") else "reviewer" if re.fullmatch(
                r"R[0-9]+", r["actor"]) else "other"
            history = issue["events"]
            response = any(e["kind"] == "response" for e in history)
            direct = r["feedback"] in ("followup", "specific")
            per_paper[r["doi"]] += 1
            totals.update({"issues": 1, "with_response": int(response), "direct": int(direct),
                           "events": len(history), "publication_anchors": sum(e["kind"] == "publication" for e in history)})
            year = r["published"][:4] if re.fullmatch(r"[12]\d{3}", r["published"][:4]) else "未知年份"
            dimensions = [("topic", topic), ("journal", journal), ("article_type", article), ("speaker", actor),
                          ("year", year), ("year_topic", year + " / " + topic),
                          ("journal_topic", journal + " / " + topic), ("article_topic", article + " / " + topic),
                          ("overall", "all")]
            for tag in issue["paper"]["disciplines"] or ["未标注"]:
                dimensions.extend([("discipline", tag), ("discipline_topic", tag + " / " + topic),
                                   ("discipline_journal", tag + " / " + journal)])
            for strategy in sorted(set(issue["strategies"])):
                dimensions.extend([("strategy", strategy), ("topic_strategy", topic + " / " + strategy)])
            for group in dimensions:
                grouped[group].update([r["feedback"]])
                distinct[group].add(r["doi"])
                outcomes[group]["later_specific"] += int(r["later"] == "specific")
                outcomes[group]["without_response"] += int(not response)
            if direct:
                distinct["direct", "all"].add(r["doi"])
            if r["feedback"] == "followup":
                outcomes["trajectory", "followup"][r["later"]] += 1
            if direct and r["feedback"] not in examples[topic]:
                examples[topic][r["feedback"]] = (r["id"], issue["title"], r["doi"])
            if r["later"] == "specific" and "later" not in examples[topic]:
                examples[topic]["later"] = (r["id"], issue["title"], r["doi"])
    totals["papers"] = len(per_paper)
    totals["direct_papers"] = len(distinct["direct", "all"])
    totals["hidden_issues"] = db.execute("SELECT count(*) FROM issues").fetchone()[0] - totals["issues"]
    totals["max_issues_per_paper"] = max(per_paper.values(), default=0)
    rows = []
    for (dim, val), counts in sorted(grouped.items()):
        group = (dim, val)
        rows.append([dim, val, len(distinct[group]), sum(counts.values()), *[counts[k] for k in FEEDBACK],
                     outcomes[group]["later_specific"], outcomes[group]["without_response"]])
    csvfile(out / "patterns.csv", ["dimension", "value", "papers", "issues", *FEEDBACK, "last_specific", "no_reply"], rows)
    return {"totals": dict(totals), "feedback": dict(grouped["overall", "all"]),
            "after_followup": dict(outcomes["trajectory", "followup"]),
            "topics": {topic: {"papers": len(distinct["topic", topic]), **grouped["topic", topic]} for topic in TOPICS},
            "journals": {k: len(distinct[d, k]) for d, k in grouped if d == "journal"},
            "reviewed_disciplines": {k: len(distinct[d, k]) for d, k in grouped if d == "discipline"},
            "examples": dict(examples)}, per_paper


def inventory(lib, out, per_paper):
    db = lib.db
    statuses = Counter()
    codes = Counter()
    by_role = Counter()
    flags = defaultdict(set)
    for k, reason in db.execute("SELECT doi,reason FROM findings"):
        flags[k].add(reason)
    files = defaultdict(lambda: defaultdict(set))
    checked = set()
    evidence = defaultdict(set)
    query = "SELECT * FROM documents ORDER BY doi,role,origin,path"
    headers = [x[0] for x in db.execute(query).description]
    csvfile(out / "files.csv", headers, db.execute(query))
    for r in db.execute(query):
        if r["status"] == "ok":
            files[r["doi"]][r["role"]].add(r["sha256"])
            checked.add(r["sha256"])
            by_role[r["role"]] += 1
    audit = list(checks(db))
    for a in audit:
        if a["identity"] == "other_doi":
            flags[a["doi"]].add("other_doi")
        if a["role"] == "peer_review" and not a["reviewer_heading"]:
            flags[a["doi"]].add("check_review_content")
        if a["role"] != "publication" and a["low_pages"]:
            flags[a["doi"]].add("check_low_text")
        evidence[a["doi"]].add(a["sha256"])
    csvfile(out / "identity.csv", ["doi", "code", "role", "sha256", "identity", "low_pages", "reviewer_heading"],
            (a.values() for a in audit))
    csvfile(out / "findings.csv", ["doi", "location", "reason", "detail"],
            db.execute("SELECT * FROM findings ORDER BY doi,location,reason"))
    csvfile(out / "low-text.csv", ["doi", "code", "role", "sha256", "page", "alphanumeric_chars"],
            db.execute("""SELECT a.doi,p.code,a.role,a.sha256,t.page,t.chars FROM active_docs a
                         JOIN papers p USING(doi) JOIN pages t USING(sha256) JOIN extracted x USING(sha256)
                         WHERE t.chars<? AND x.extractor=? ORDER BY p.code,a.doi,a.role,a.sha256,t.page""", (LOW, PARSER)))
    failed = list(db.execute("""SELECT a.doi,a.role,f.sha256,f.error FROM active_docs a
                              JOIN failures f USING(sha256) ORDER BY a.doi,a.role,f.sha256"""))
    for row in failed:
        flags[row[0]].add("extraction_failed")
    csvfile(out / "failed.csv", ["doi", "role", "sha256", "error"], failed)
    headers = ["doi", "title", "journal", "published", "article_type", "cohort", "family", "code", "blocked",
               "file_coverage", "publication", "peer_review", "author_response", "decision_letter", "extracted",
               "reviewed_issues", "flags", "sources", "progress", "pmcid", "study", "disciplines", "discipline_basis"]
    labels = discipline_fields(db)
    origins = Counter()
    groups = defaultdict(Counter)
    csvfile(out / "discipline-sources.csv", ["doi", "discipline", "basis", "location", "selected"],
            db.execute("SELECT * FROM paper_disciplines ORDER BY doi,selected DESC,basis,location,tag"))
    queue = []
    journal_groups = defaultdict(Counter)
    with atomic(out / "inventory.csv") as stream:
        stream.write("\ufeff")
        writer = csv.writer(stream)
        writer.writerow(headers)
        for r in db.execute("SELECT * FROM papers ORDER BY doi"):
            key = r["doi"]
            info = files.get(key, {})
            coverage = ("neither", "publication_only", "review_only", "both")[int(bool(info.get("publication"))) +
                                                                             2*int(bool(info.get("peer_review")))]
            statuses[coverage] += 1
            codes[r["cohort"]] += 1
            n = len(evidence[key])
            fields = [r[k] for k in headers[:9]]
            counts = [len(info.get(k, ())) for k in headers[10:14]]
            group = journal_groups[r["journal"] or "未知期刊"]
            active = r["cohort"] == "development" and not r["blocked"]
            group.update({"articles": 1, coverage: 1, "blocked": r["blocked"], "eligible": int(
                r["cohort"] == "unassigned" and not r["blocked"] and bool(counts[1] or counts[3])),
                "development": int(active), "extracted": int(n > 0), "reviewed": int(per_paper[key] > 0),
                "issues": per_paper[key], "dated": int(bool(r["published"]))})
            if counts[0] > 1 or counts[1] > 1:
                flags[key].add("multiple_sources")
            if counts[2] and not counts[1]:
                flags[key].add("reply_without_review")
            notices = ",".join(sorted(flags[key]))
            tags, basis = labels[key]["disciplines"], labels[key]["discipline_basis"]
            origins[basis] += 1
            for tag in tags or ["未标注"]:
                groups[tag].update({"articles": 1, basis: 1, "reviewed": int(per_paper[key] > 0), "issues": per_paper[key]})
            writer.writerow([cell(v) for v in fields + [coverage] + counts +
                             [n, per_paper[key], notices, r["sources"], r["progress"], r["pmcid"], r["study"],
                              ";".join(tags), basis]])
            if r["cohort"] == "development" and not r["blocked"] and info:
                state = ("extract" if n < sum(counts) else "inspect" if not counts[1] or
                         "other_doi" in flags[key] else "review" if not per_paper[key] else "has_issues")
                queue.append((key, r["code"], r["journal"], state, n, per_paper[key], notices))
    csvfile(out / "queue.csv", ["doi", "code", "journal", "next_step", "extracted", "reviewed_issues", "flags"], queue)
    fields = ["articles", "both", "publication_only", "review_only", "neither", "dated", "blocked", "eligible",
              "development", "extracted", "reviewed", "issues"]
    csvfile(out / "journals.csv", ["journal"] + fields,
            ([k] + [group[x] for x in fields] for k, group in sorted(journal_groups.items(),
                 key=lambda r: (-r[1]["articles"], r[0]))))
    columns = ["articles", "source", "inferred", "provisional", "manual", "unlabelled", "reviewed", "issues"]
    csvfile(out / "disciplines.csv", ["discipline"] + columns,
            ([tag] + [counts[c] for c in columns] for tag, counts in sorted(groups.items())))
    count = db.execute("SELECT count(*) FROM documents WHERE status='ok'").fetchone()[0]
    page_count = db.execute("""SELECT coalesce(sum(x.pages),0) FROM active_docs a JOIN extracted x USING(sha256)
                  WHERE x.extractor=? AND NOT EXISTS(SELECT 1 FROM failures f WHERE f.sha256=a.sha256)""", (PARSER,)).fetchone()[0]
    return {"articles": sum(statuses.values()), "coverage": dict(statuses), "cohorts": dict(codes), "pages": page_count,
            "discipline_basis": dict(origins), "labelled": sum(origins.values()) - origins["unlabelled"],
            "unlabelled": origins["unlabelled"],
            "journal_count": len(journal_groups), "dated": sum(g["dated"] for g in journal_groups.values()),
            "eligible": sum(g["eligible"] for g in journal_groups.values()),
            "incoming": int(lib.state("incoming", 0)), "files_by_role": dict(by_role), "readable_paths": count,
            "distinct_files": len(checked), "extracted": len(audit), "failed": len(failed),
            "catalogues": json.loads(lib.state("catalogues", "{}")), "flags_to_check": sum(map(len, flags.values())),
            "scan_notices": db.execute("SELECT count(*) FROM findings").fetchone()[0],
            "blocked": db.execute("SELECT count(*) FROM papers WHERE blocked=1").fetchone()[0],
            "registered": lib.state("register") == "1",
            "low_review_pages": sum(r["low_pages"] for r in audit if r["role"] != "publication"),
            "stale_sources": db.execute("""SELECT count(*) FROM history h WHERE NOT EXISTS
                        (SELECT 1 FROM documents d WHERE d.sha256=h.sha256 AND d.doi=h.doi AND d.status='ok')""").fetchone()[0]}


def alignment(db, out):
    stats = Counter()
    rows = []
    labels = defaultdict(list)
    for r in db.execute("""SELECT c.doi,c.id,c.speaker,c.sha256,c.first,c.last,c.phrase,a.sha256,a.first,a.last
                           FROM current_events c JOIN events a ON a.doi=c.doi AND a.id=c.id AND a.seq=2
                           WHERE c.seq=1 AND a.kind='response' ORDER BY c.doi,c.id"""):
        labels[r[0]].append(tuple(r)[1:])
    with atomic(out / "candidates.jsonl") as paired, atomic(out / "echoes.jsonl") as repeated:
        for (key,) in db.execute("""SELECT DISTINCT doi FROM active_docs
                                     WHERE role IN ('peer_review','decision_letter') ORDER BY doi"""):
            links, shared = list(pairs(db, key)), list(echoes(db, key))
            stats.update({"candidate_links": len(links), "candidate_papers": int(bool(links)),
                          "repeated_passages": len(shared), "repeat_papers": int(bool(shared))})
            for item in links:
                paired.write(encode(item) + "\n")
            for item in shared:
                repeated.write(encode(item) + "\n")
            for uid, speaker, review, first, last, phrase, response, start, stop in labels[key]:
                hits, anchors = 0, 0
                for item in shared:
                    r, q = item["request"], item["quote"]
                    if not (r["speaker"] == ("editor" if speaker == "编辑" else speaker)
                            and review == r["sha256"] and response == q["sha256"]
                            and first <= r["page"] <= last and start <= q["page"] <= stop):
                        continue
                    hits += 1
                    snippet = db.execute("SELECT substr(text,?,?) FROM pages WHERE sha256=? AND page=?",
                                         (r["start"]+1, r["stop"]-r["start"], review, r["page"])).fetchone()[0]
                    anchors += int(compact(phrase) in compact(snippet))
                rows.append((key, uid, hits, anchors))
                stats.update({"comparison_issues": 1, "same_pages": int(hits > 0), "same_anchor": int(anchors > 0)})
    csvfile(out / "alignment.csv", ["doi", "issue_id", "matching_page_pairs", "also_matching_request_phrase"], rows)
    return {k: stats[k] for k in ("candidate_links", "candidate_papers", "repeated_passages", "repeat_papers",
                                  "comparison_issues", "same_pages", "same_anchor")}


def markdown(s):
    t, c, f = Counter(s["totals"]), Counter(s["coverage"]), Counter(s["feedback"])
    delta = Counter(s["transfer"])
    lines = ["# 公开审稿语料库 · 本机清点与归纳", "",
             f"已登记 **{s['articles']:,} 篇**，其中本次转入目录出现 {s['incoming']:,} 个 DOI。"
             f"两类文件都能读取的有 **{c['both']:,} 篇**。目前可用于归纳的是 **{t['papers']:,} 篇、{t['issues']:,} 条已复核争议**。", "",
             "**[按学科、期刊、文章类型和问题筛选案例](cases.html)**　·　**[阅读七个主题的处理对照](synthesis.md)**", "",
             f"[学科清单](disciplines.csv)按 DOI 去重后有 **{s['labelled']:,} 篇带标签**，"
             f"{s['unlabelled']:,} 篇未标注。其中来源自带 {s['discipline_basis'].get('source', 0):,} 篇，"
             f"模型推断 {s['discipline_basis'].get('inferred', 0):,} 篇，试标 {s['discipline_basis'].get('provisional', 0):,} 篇，"
             f"人工确认 {s['discipline_basis'].get('manual', 0):,} 篇。"
             "跨学科分组允许交叉，不可相加。查看[逐条标注来源及是否采用](discipline-sources.csv)。", "",
             "[逐篇清单](inventory.csv) · [按刊覆盖](journals.csv) · [文件及版本](files.csv) · [待处理](queue.csv) · [异常](findings.csv) · "
             "[分组统计](patterns.csv) · [逐条证据](issues.jsonl) · [汇总数据](summary.json)", "",
             "## 先查文件", "",
             f"[转入前后对照](transfer.csv)以原有 {delta['baseline']:,} 个 DOI 为基准。" +
             (f"本次与原清单重叠 {delta['existing_dois']:,} 篇，新增 {delta['new_dois']:,} 篇。"
              f"按 DOI、类别和摘要去重，转入可读文件中与原件相同 {delta['reused_files']:,} 份，"
              f"新增 {delta['new_files']:,} 份，其中 {delta['other_versions']:,} 份与原件同类但内容不同。"
              f"未通过文件检查的转入路径 {delta['nonpassing_paths']:,} 个。" if delta["in_transfer"] else
              "转入目录尚未识别到论文，以下数量只描述本机材料。"),
             "", f"原基线中有 {delta['missing_baseline_files']} 份文件在当前清单找不到相同内容。"
             "转入清单中出现某篇论文只表示有记录，文件是否到位须另查。", "",
             f"清单含 {s['journal_count']} 个期刊分组，已复核争议来自 {len(s['journals'])} 个分组。"
             f"有 {s['dated']:,} 篇具备日期字段。仍有 {s['eligible']:,} 篇含可读审稿材料或编辑信，符合新增分组条件。"
             "日期缺失的记录不按 DOI 猜测年份。", "",
             "| 两类文件的可读情况 | 按 DOI 计数 |", "|---|---:|"]
    for key, name in (("both", "正文和审稿"), ("publication_only", "仅正文"), ("review_only", "仅审稿"), ("neither", "两类均未读到")):
        lines.append(f"| {name} | {c[key]:,} |")
    lines += ["", f"共 {s['readable_paths']:,} 个可读路径，{s['distinct_files']:,} 个不同文件。"
              "这里只检查文件与所标类别。文件可读不能证明已拿到发表版和全部往来。只有作者回复时不计入有审稿。",
              "", f"需隔离复核 {s['blocked']} 篇，已提取开发文件 {s['extracted']} 份、{s['pages']:,} 页，提取失败 {s['failed']} 份。"
              f"审稿往来中有 {s['low_review_pages']} 页可提取文字较少。"
              "先查[首页与标题信号](identity.csv)、[低文本页](low-text.csv)及[失败列表](failed.csv)。",
              "", f"自动提出 {s['candidate_links']} 个[待核配对](candidates.jsonl)，涉及 {s['candidate_papers']} 篇。"
              "同一问题可能同时出现在原始报告和回复信中。核对前不计为争议，未命中不能说明没有回复。",
              "", f"在 {s['repeat_papers']} 篇中发现 {s['repeated_passages']} 处[连续重复片段](echoes.jsonl)。"
              f"以 {s['comparison_issues']} 条已定位的意见和回复[回查](alignment.csv)，{s['same_pages']} 条对上发言人和双方页码范围，"
              f"其中 {s['same_anchor']} 条还覆盖原意见定位短语。复述只帮助定位，不能证明后面哪句话是作者答复，也不能衡量解读准确率。",
              "", f"在 {s['leads']['papers']} 篇的审稿和编辑段落内找到 {s['leads']['matches']} 条[关键词线索](leads.csv)。"
              "按英文关键词找原文，每段每类保留首处位置，可能命中背景说明、否定句或复审评价。"
              "可按期刊、题型、发言人、页码和附近有无提问措辞筛选。线索不进入以下统计。",
              "", "## 哪些回复之后仍有疑问", "",
              f"{t['with_response']} 条争议能定位到作者回复。{t['direct_papers']} 篇的 {t['direct']} 条有同一事项的后续证据。"
              f"共 {t['events']} 处事件定位，其中 {t['publication_anchors']} 处为发表版核查。"
              f"另有 {t['hidden_issues']} 条已有记录因来源缺失、冲突或隔离而暂不汇总。", "",
              "| 主题 | 论文 | 争议 | 继续追问 | 直接评价 | 整轮评价 | 相关或换人 | 未知 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for tag, name in TOPICS.items():
        counts = Counter(s["topics"][tag])
        lines.append(f"| {tag}　{name} | {counts['papers']} | {sum(counts[k] for k in FEEDBACK)} | "
                     f"{counts['followup']} | {counts['specific']} | {counts['general']} | "
                     f"{counts['related']+counts['cross_reviewer']} | {counts['unknown']} |")
    lines += [f"| **合计** | **{t['papers']}** | **{t['issues']}** | **{f['followup']}** | **{f['specific']}** | "
              f"**{f['general']}** | **{f['related']+f['cross_reviewer']}** | **{f['unknown']}** |", "",
              "反馈按所选答复后的第一次匹配分类。同一篇论文可涉及多个主题。直接评价可能保留疑虑，整轮认可和未再提及均不足以确认单项解决。"]
    later = Counter(s["after_followup"])
    if f["followup"]:
        lines += ["", f"在 {f['followup']} 条持续追问中，最后另有单项评价 {later['specific']} 条，"
                  f"另有整轮评价 {later['general']} 条，没有更晚匹配评价 {later['unknown']} 条，"
                  f"其他 {sum(later[k] for k in ('related', 'cross_reviewer', 'followup'))} 条。"]
    lines += ["", "## 优先对照的案例", "",
              "下列例子按 DOI 顺序选取，每类最多一例。根据标题和编号回查逐条证据，比较为什么出现不同反馈。", ""]
    for tag in TOPICS:
        rows = s["examples"].get(tag, {})
        if rows:
            labels = defaultdict(list)
            for k, label in (("followup", "追问"), ("specific", "单项评价"), ("later", "再答后单项评价")):
                if k in rows:
                    labels[tuple(rows[k])].append(label)
            lines.append("- **" + TOPICS[tag] + "**　" + "　·　".join(
                " → ".join(labels[item]) + " " + escaped(item[0]) + " " + escaped(item[1]) for item in labels))
    lines += ["", "按学科、期刊、文章类型、主题及回应策略的数量见分组统计。每个分组按 DOI 去重。"
              "策略允许一条争议有多个标签，可能涵盖后续行动，不能用它计算首次回复的成功率。"
              "样本经过选择，不能由此推断各刊要求、审稿问题发生率或论文接收概率。", ""]
    if not s["registered"]:
        lines += ["**没有载入既往接触对照表。** 建立独立测试前需要核清既往用途。", ""]
    return "\n".join(lines)


def report(lib):
    prepare(lib)
    out = safe(lib.work, "reports")
    out.mkdir(exist_ok=True)
    with lib.db:
        lib.db.execute("BEGIN")
        stats, per_paper = aggregate(lib.db, out)
        info = inventory(lib, out, per_paper)
        stats["transfer"] = compare_transfer(lib.db, out)
        stats["leads"] = write_leads(lib.db, out, csvfile)
        stats.update(info, **alignment(lib.db, out))
        write_views(lib, out, stats, TOPICS, FEEDBACK, escaped)
        jsonfile(out / "summary.json", stats)
        with atomic(out / "overview.md") as f:
            f.write(markdown(stats))
    return stats
