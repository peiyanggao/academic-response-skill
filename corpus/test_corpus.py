"""Offline regression cases with synthetic materials. / 用虚构材料做离线回归测试。"""
import csv
import json
import tempfile
import unittest
from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from .__main__ import verify
from .benchmark import annotated, fixture, simulated_rows
from .extract import Headings, extract, page_text
from .guard import quarantine_check
from .inputs import strip_url
from .issues import import_rows, preflight, prepare, read_jsonl
from .reports import report
from .review import batch, packet
from .scan import allocate, probe, scan
from .store import Library, compact, doi, encode, safe, sha


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(encode(data), encoding="utf-8")


def folder(inbox, record):
    return inbox / "materials/by_doi" / record["doi"].replace("/", "_")


class TestCorpus(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.inbox = self.root / "transfer"
        self.inbox.mkdir()
        self.lib = Library(self.root, self.root / "work", self.inbox)
        self.addCleanup(self.lib.close)
        self.db = self.lib.db

    def value(self, sql, args=()):
        return self.db.execute(sql, args).fetchone()[0]

    def load(self, numbers=(0,)):
        fixtures = [fixture(self.inbox, n) for n in numbers]
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        extract(self.lib)
        return fixtures

    def row(self):
        return next(simulated_rows(self.lib))

    def test_normalization_and_safe_paths(self):
        self.assertEqual(doi(" DOI: 10.9999/Ex.A(3))."), "10.9999/ex.a(3)")
        self.assertEqual(doi("https://doi.org/10.9999%2FSample_A?token=x#fig"), "10.9999/sample_a")
        self.assertEqual(compact("co‐effi cient ﬂow\n测试"), "coefficientflow测试")
        self.assertEqual(strip_url("https://example.org/path?token=secret#fragment"), "https://example.org/path")
        self.assertEqual(strip_url("https://login:pw@example.org/path"), "")
        for v in (None, "", "10.12/x", "not-a-doi", "10.1234/a b"):
            with self.assertRaises(ValueError):
                doi(v)
        for name in ("../x", "a/../x", "C:\\x", "/tmp/a", "./ok", "a//b"):
            with self.assertRaises(ValueError):
                safe(self.root, name)
        (self.inbox / "link").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            safe(self.inbox, "link/file")
        with self.assertRaises(ValueError):
            Library(self.root, self.inbox / "inner", self.inbox)

    def test_catalogue_merge_and_scope(self):
        item = fixture(self.inbox, 0)
        key = item["doi"]
        (self.inbox / "catalog.csv").write_text("doi,title\n" + key + "," + item["title"] +
                                                "\nhttps://doi.org/" + key.upper() + ",\ninvalid,\n", encoding="utf-8")
        status = self.inbox / "progress/download_status.csv"
        status.parent.mkdir()
        status.write_text("doi,publication_state,peer_review_state\n" + key + ",ok,ok\n10.9999/missing,ok,ok\n")
        info = scan(self.lib)
        self.assertEqual(info["papers"], 2)
        self.assertEqual(report(self.lib)["coverage"], {"neither": 1, "both": 1})
        self.assertEqual(set(r[0] for r in self.db.execute("SELECT reason FROM findings")), {"duplicate_row", "invalid_doi"})
        self.assertEqual(extract(self.lib), {})
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {"development": 1})
        self.assertEqual(extract(self.lib)["succeeded"], 2)
        self.assertEqual(scan(self.lib)["cache_hits"], 2)
        self.assertEqual(scan(self.lib, rehash=True)["hashed"], 2)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        self.assertEqual(extract(self.lib), {})
        self.assertEqual(self.value("SELECT count(*) FROM history"), 2)
        with self.assertRaises(ValueError):
            allocate(self.lib, "changed", 20)

    def test_snapshot_interrupt_and_partial_extraction(self):
        for i in (0, 1, 2):
            fixture(self.inbox, i)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        result = extract(self.lib, limit=1)
        self.assertEqual((result["succeeded"], result["pending"]), (1, 3))
        with patch("corpus.extract.page_text", side_effect=RuntimeError("test")):
            self.assertEqual(extract(self.lib, limit=1)["failed"], 1)
        self.assertEqual(report(self.lib)["failed"], 1)
        self.assertEqual(extract(self.lib)["succeeded"], 3)
        self.assertEqual(self.value("SELECT count(*) FROM pages"), 4)
        self.assertEqual(report(self.lib)["failed"], 0)
        fixture(self.inbox, 4)
        with patch("corpus.scan.inspect", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                scan(self.lib)
        self.assertEqual(self.value("SELECT count(*) FROM papers"), 3)
        self.assertEqual(scan(self.lib)["papers"], 4)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {"holdout": 1})
        self.assertEqual(extract(self.lib), {})
        self.assertEqual(self.value("SELECT count(*) FROM pages"), 4)

    def test_digest_mismatch_versions_and_withdrawal(self):
        item = self.load()[0]
        f = folder(self.inbox, item)
        path = f / "peer_review.txt"
        actual = path.read_bytes()
        saved = deepcopy(item)
        row = self.row()
        import_rows(self.lib, [row])
        path.write_bytes(actual + b"correction")
        with self.assertRaisesRegex(ValueError, "resized file"):
            verify(self.lib)
        scan(self.lib)
        self.assertEqual(self.value("SELECT status FROM documents WHERE role='peer_review'"), "hash_mismatch")
        self.assertEqual(report(self.lib)["totals"]["hidden_issues"], 1)
        item["files"][1].update(sha256=sha(path), bytes=path.stat().st_size)
        save(f / "metadata.json", item)
        scan(self.lib)
        self.assertEqual(extract(self.lib)["succeeded"], 1)
        self.assertEqual(self.value("SELECT count(*) FROM history"), 3)
        self.assertEqual(report(self.lib)["totals"]["hidden_issues"], 1)
        path.unlink()
        scan(self.lib)
        self.assertEqual(self.value("SELECT status FROM documents WHERE role='peer_review'"), "missing")
        path.write_bytes(actual)
        save(f / "metadata.json", saved)
        scan(self.lib)
        self.assertEqual(report(self.lib)["totals"]["issues"], 1)
        with self.db:
            self.db.execute("UPDATE extracted SET extractor='stale'")
        self.assertEqual(report(self.lib)["totals"]["hidden_issues"], 1)
        self.assertEqual(extract(self.lib)["succeeded"], 2)
        self.assertEqual(verify(self.lib)["registered_development_issues"], 1)

    def test_untrusted_or_incomplete_transfer(self):
        item = fixture(self.inbox, 0)
        f = folder(self.inbox, item)
        (f / "letter.part").write_text("unverified")
        (f / "decision_letter_02.txt").write_text("not in metadata")
        (f / "linked").symlink_to(self.inbox)
        item["files"][0]["status"] = "needs_review"
        item["files"][1]["role"] = "author_response"
        item["files"].extend([{"role": "decision_letter", "path": "../../other.pdf"},
                              {"role": "peer_review", "path": "linked/name.pdf"}])
        save(f / "metadata.json", item)
        scan(self.lib)
        flags = {r[0] for r in self.db.execute("SELECT reason FROM findings")}
        self.assertTrue({"unsafe_path", "role_conflict", "partial_download", "undeclared_file",
                         "check_source_status"} <= flags, flags)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        self.assertEqual(self.value("SELECT count(*) FROM documents WHERE status='ok'"), 0)
        self.assertEqual(self.value("SELECT blocked FROM papers"), 1)
        (f / "metadata.json").write_text("bad json")
        (self.inbox / "catalog.csv").write_text("doi\n" + item["doi"] + "\n")
        scan(self.lib)
        self.assertEqual(self.value("SELECT reason FROM findings WHERE reason='invalid_metadata'"), "invalid_metadata")

    def test_wrong_document_and_alias(self):
        first = fixture(self.inbox, 0)
        second = fixture(self.inbox, 1)
        src, dest = folder(self.inbox, first), folder(self.inbox, second)
        valid = (dest / "peer_review.txt").read_bytes()
        original = deepcopy(second)
        (dest / "peer_review.txt").write_bytes((src / "peer_review.txt").read_bytes())
        second["files"][1] = first["files"][1]
        save(dest / "metadata.json", second)
        scan(self.lib)
        self.assertEqual(self.value("SELECT count(*) FROM papers WHERE blocked"), 2)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        self.assertEqual(extract(self.lib), {})
        (dest / "peer_review.txt").write_bytes(valid)
        save(dest / "metadata.json", original)
        scan(self.lib)
        self.assertEqual(self.value("SELECT count(*) FROM papers WHERE blocked"), 0)
        self.assertEqual(self.value("SELECT count(*) FROM history"), 5)
        self.assertEqual(self.value("SELECT count(*) FROM trusted_hashes"), 4)
        second["doi"] = "10.9999/unrelated"
        save(dest / "metadata.json", second)
        scan(self.lib)
        self.assertGreater(self.value("SELECT count(*) FROM findings WHERE reason='doi_conflict'"), 0)

    def test_historical_and_future_version_isolation(self):
        hold = self.load([2])[0]
        self.assertEqual(self.value("SELECT cohort FROM papers"), "holdout")
        item = fixture(self.inbox, 0)
        f = folder(self.inbox, item)
        save(f / "metadata.json", dict(item, version_of=hold["doi"]))
        scan(self.lib)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        self.assertEqual(self.value("SELECT count(*) FROM papers WHERE cohort='holdout'"), 2)
        save(f / "metadata.json", item)
        scan(self.lib)
        self.assertEqual(extract(self.lib), {})
        self.assertEqual(self.value("SELECT count(*) FROM pages"), 0)
        self.assertEqual(self.value("SELECT count(DISTINCT family) FROM papers"), 1)
        with self.assertRaises(ValueError):
            packet(self.lib, item["doi"], include_text=True)
        with self.assertRaises(ValueError):
            import_rows(self.lib, [annotated(item["doi"], item["files"][1]["sha256"], item["files"][0]["sha256"])])
        self.assertGreaterEqual(quarantine_check(self.db, self.root)["protected"], 1)
        for token in (item["title"], item["doi"].upper()):
            save(self.root / "knowledge/copy.json", {"unsafe": token})
            with self.assertRaisesRegex(ValueError, "Restricted paper"):
                quarantine_check(self.db, self.root)

    def test_reused_holdout_hash_after_folder_is_gone(self):
        reserved = self.load([2])[0]
        home = folder(self.inbox, reserved)
        earlier = (home / "peer_review.txt").read_bytes()
        home.rename(self.root / "removed")
        new = fixture(self.inbox, 0)
        dest = folder(self.inbox, new)
        (dest / "peer_review.txt").write_bytes(earlier)
        new["files"][1] = reserved["files"][1]
        save(dest / "metadata.json", new)
        scan(self.lib)
        self.assertEqual(self.value("SELECT blocked FROM papers WHERE doi=?", (new["doi"],)), 1)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        self.assertEqual(extract(self.lib), {})

    def test_metadata_identity_and_cohort_conflict(self):
        a, b = self.load((0, 2))
        home = folder(self.inbox, a)
        save(home / "metadata.json", dict(a, parent_doi=b["doi"]))
        scan(self.lib)
        self.assertEqual(self.value("SELECT count(*) FROM findings WHERE reason='family_conflict'"), 2)
        self.assertEqual(self.value("SELECT count(*) FROM active_docs"), 0)
        save(home / "metadata.json", dict(a, title=b["title"]))
        scan(self.lib)
        self.assertEqual(self.value("SELECT count(*) FROM papers WHERE blocked"), 2)

    def test_register_cannot_disappear(self):
        item = fixture(self.inbox, 0)
        reg = self.root / "docs/review-2020/doi-register.json"
        save(reg, {"schema_version": 1, "by_doi": {item["doi"]: {"group": "early_read"}}})
        scan(self.lib)
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        reg.unlink()
        with self.assertRaisesRegex(ValueError, "register"):
            scan(self.lib)
        self.assertEqual(self.value("SELECT cohort FROM papers"), "early_read")

    def test_html_xml_and_broken_downloads(self):
        for name, body, status in (("a.pdf", b"<html>", "not_pdf"), ("b.pdf", b"%PDF-1.5\n", "truncated_pdf"),
                ("c.htm", b"<title>Sign in</title>", "login_page"), ("d.txt", b"\x00", "empty_text"),
                ("e.xml", b"<!ENTITY a 'test'><doc>bad</doc>", "xml_entity"),
                ("f.xml", b"<bad>", "invalid_xml"), ("g.zip", b"zip", "unsupported_format")):
            path = self.inbox / name
            path.write_bytes(body)
            self.assertEqual(probe(path)[1], status)
        for name, body in (("web.html", "<style>a{}</style><h1>Review</h1><script>noise</script><p>ok</p>"),
                           ("article.xml", "<article><title>Review</title><p>ok</p></article>")):
            path = self.inbox / name
            path.write_text(body)
            self.assertEqual(probe(path), (1, "ok"))
            self.assertEqual(" ".join(next(page_text(path)).split()), "Review ok")

    def test_separate_letters_and_roles(self):
        item = fixture(self.inbox, 0)
        f = folder(self.inbox, item)
        review = f / "peer_review.txt"
        review.write_text("Reviewer #2:\n1. Please clarify the denominator.\n")
        answer = f / "author_response_01.txt"
        answer.write_text("Reviewer #2:\nResponse 1: We reported the total.\n")
        letter = f / "decision_letter_01.txt"
        letter.write_text("Decision letter\nCheck the presentation of the rate.")
        item["files"] = {"publication": "publication.txt", "peer_review": {"round": 1, "path": review.name},
                         "author_response": [{"path": answer.name, "round": 1}],
                         "decision_letter": {"path": str(letter.relative_to(self.inbox))}}
        save(f / "metadata.json", item)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        self.assertEqual(extract(self.lib)["succeeded"], 4)
        doc = packet(self.lib, item["doi"], include_text=True)
        self.assertEqual([p["basis"] for p in doc["pairs"]], ["speaker_round_point"])
        row = self.row()
        row["events"][1].update(sha256=sha(answer), role="author_response")
        self.assertEqual(import_rows(self.lib, [row])["added"], 1)
        row["events"] = [dict(row["events"][0], role="decision_letter", speaker="editor",
                              sha256=sha(letter), phrase="Check the presentation")]
        row.update(strategies=[], id="editor-1")
        self.assertEqual(import_rows(self.lib, [row])["added"], 1)
        stats = report(self.lib)
        self.assertEqual(stats["totals"]["with_response"], 1)
        self.assertEqual(stats["feedback"], {"unknown": 2})
        (f / "peer_review.txt").unlink()
        scan(self.lib)
        self.assertEqual(report(self.lib)["coverage"], {"publication_only": 1})
        self.assertEqual(report(self.lib)["totals"]["hidden_issues"], 1)

    def test_wrong_article_cover_and_short_text(self):
        item = fixture(self.inbox, 0)
        path = folder(self.inbox, item) / "publication.txt"
        path.write_text("10.9999/different\nResults show the total.")
        item["files"][0] = {"path": path.name}
        save(path.parent / "metadata.json", item)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        extract(self.lib)
        with self.assertRaisesRegex(ValueError, "identity"):
            import_rows(self.lib, [self.row()])
        self.assertEqual(packet(self.lib, item["doi"])["files"][1]["low_text"], [1])

    def test_logical_order_and_anchors(self):
        self.load()
        row = self.row()
        for field, wrong in (("pages", "2"), ("phrase", "does not exist"), ("sha256", "0"*64),
                             ("role", "publication"), ("speaker", "author")):
            bad = deepcopy(row)
            bad["events"][0][field] = wrong
            with self.assertRaises(ValueError):
                import_rows(self.lib, [bad])
        for bad in (dict(row, reviewed=False), dict(row, topic="Z"), dict(row, id="D31.1"),
                    dict(row, events=row["events"][:1]), dict(row, events=row["events"][::-1])):
            with self.assertRaises(ValueError):
                import_rows(self.lib, [bad])
        q, a, pub = row["events"]
        cross = dict(q, kind="feedback", assessment="followup", speaker="R3")
        with self.assertRaisesRegex(ValueError, "Reviewer mismatch"):
            import_rows(self.lib, [dict(row, events=[q, a, cross])])
        reply = dict(row, events=[q, a, dict(cross, speaker="R2"), a,
                                 dict(cross, speaker="R2", assessment="specific"), pub])
        self.assertEqual(import_rows(self.lib, [reply])["events"], 6)
        stats = report(self.lib)
        self.assertEqual(stats["after_followup"], {"specific": 1})
        self.assertEqual(stats["feedback"], {"followup": 1})
        self.assertEqual(verify(self.lib)["registered_development_issues"], 1)

    def test_jsonl_atomicity_and_updates(self):
        self.load()
        row = self.row()
        file = self.root / "batch.jsonl"
        file.write_text(encode(row) + "\n{")
        with self.assertRaises(ValueError):
            import_rows(self.lib, read_jsonl(file))
        with self.assertRaises(ValueError):
            import_rows(self.lib, [row, row])
        self.assertEqual(self.value("SELECT count(*) FROM issues"), 0)
        self.assertEqual(import_rows(self.lib, [row]), {"added": 1, "events": 3})
        self.assertEqual(import_rows(self.lib, [row]), {"unchanged": 1})
        changed = dict(row, remaining="updated")
        with self.assertRaises(ValueError):
            import_rows(self.lib, [changed])
        self.assertEqual(import_rows(self.lib, [changed], update=True)["updated"], 1)
        self.assertEqual(self.value("SELECT count(*) FROM previous_issues"), 1)
        self.assertEqual(self.value("SELECT count(*) FROM events"), 3)

    def test_preflight_returns_all_bad_line_numbers_without_writing(self):
        self.load()
        record = self.row()
        path = self.root / "preview.jsonl"
        path.write_text("\n".join([encode(record), "", encode(dict(record, reviewed=False)), "{",
                                   encode(dict(record, id="another")), encode(record)]))
        rows = list(preflight(self.lib, path))
        self.assertEqual([r[0] for r in rows if r[3] == "invalid"], [3, 4, 6])
        self.assertEqual([r[0] for r in rows if r[3] == "added"], [1, 5])
        self.assertEqual(self.value("SELECT count(*) FROM issues"), 0)
        self.assertEqual(self.value("SELECT count(*) FROM events"), 0)

    def test_counts_are_paper_aware(self):
        self.load((0, 1))
        rows = list(simulated_rows(self.lib))
        rows.extend(dict(rows[0], id=f"q-{i}", strategies=["clarify", "clarify", "narrow"]) for i in range(5))
        import_rows(self.lib, rows)
        data = report(self.lib)
        self.assertEqual(data["totals"]["issues"], 7)
        self.assertEqual(data["totals"]["max_issues_per_paper"], 6)
        self.assertEqual(data["topics"]["C"]["papers"], 2)
        self.assertEqual(data["totals"]["direct"], 0)
        with (self.lib.work / "reports/patterns.csv").open(encoding="utf-8-sig") as stream:
            group = next(x for x in csv.DictReader(stream) if x["dimension"] == "strategy" and x["value"] == "clarify")
        self.assertEqual((group["papers"], group["issues"]), ("2", "7"))

    def test_pagination_and_quoted_reviewer(self):
        parser = Headings("peer_review")
        pages = ["Version 0:\nReviewer #2:\n1. A change of 0.25.\n2.5 mg is a dose.\n", "Extra text.\nResponse: Updated.\nReviewer #1:\n"]
        segments = [s for n, t in enumerate(pages, 1) for s in parser.split(n, t)]
        self.assertEqual([r[5] for r in segments], ["version", "reviewer", "reviewer", "reviewer", "reply", "quoted_reviewer"])
        for page, end, *_, text in segments:
            self.assertEqual(text, pages[page-1][end-len(text):end])

    def test_batch_resume_and_no_leakage(self):
        self.load((0, 1, 2, 3))
        prepare(self.lib)
        first = batch(self.lib, 2)
        self.assertEqual((first["count"], first["more"]), (2, True))
        one, two = map(json.loads, Path(first["path"]).read_text().splitlines())
        self.assertFalse(any("content" in doc for doc in one["files"]))
        self.assertTrue(two["doi"].endswith("-1"))
        final = batch(self.lib, 2, after=first["last_doi"], include_text=True)
        self.assertEqual((final["count"], final["more"]), (1, False))
        last = json.loads(Path(final["path"]).read_text())
        self.assertTrue(last["doi"].endswith("-3"))
        self.assertTrue(all("content" in doc for doc in last["files"]))
        import_rows(self.lib, simulated_rows(self.lib))
        self.assertEqual(batch(self.lib, 2), {"count": 0})
        self.assertEqual(batch(self.lib, 10, include_reviewed=True)["count"], 3)
        with self.assertRaises(ValueError):
            batch(self.lib, -1)

    def test_empty_and_public_only_snapshot(self):
        self.assertEqual(scan(self.lib)["papers"], 0)
        self.assertEqual(report(self.lib)["totals"]["issues"], 0)
        item = fixture(self.inbox, 0)
        home = folder(self.inbox, item)
        (home / "peer_review.txt").unlink()
        save(home / "metadata.json", dict(item, files=item["files"][:1]))
        scan(self.lib)
        self.assertEqual(report(self.lib)["coverage"], {"publication_only": 1})
        self.assertEqual(allocate(self.lib, "test", 10), {})
        self.assertEqual(extract(self.lib), {})
        self.assertEqual(batch(self.lib, 25), {"count": 0})

    def test_leads_exclude_replies_and_do_not_become_issues(self):
        item = fixture(self.inbox, 0)
        home = folder(self.inbox, item)
        text = ("Reviewer #2:\nPlease clarify the denominator and the confidence interval.\n"
                "Response: Our sample size calculation considered selection bias.\n")
        (home / "peer_review.txt").write_text(text)
        item["files"][1] = {"path": "peer_review.txt"}
        save(home / "metadata.json", item)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        extract(self.lib)
        hints = packet(self.lib, item["doi"])["leads"]
        self.assertEqual([h["topic_hint"] for h in hints], ["C"])
        for h in hints:
            self.assertEqual(text[h["start"]:h["stop"]], h["term"])
            self.assertTrue(h["has_request_cue"])
        s = report(self.lib)
        self.assertEqual((s["leads"]["papers"], s["totals"]["issues"]), (1, 0))

    def test_quotes_are_only_locators(self):
        item = fixture(self.inbox, 0)
        home = folder(self.inbox, item)
        q = "1. Please clarify the denominator for each rate in the main table and include counts for all participants."
        answer = "We reported the total."
        body = "Version 0:\nReviewer #2:\n" + q + "\nAuthor responses:\nReviewer #2:\n" + q + "\n" + answer
        item["files"][1] = {"role":"peer_review", "path":"peer_review.txt"}
        save(home / "metadata.json", item)
        (home / "peer_review.txt").write_text(body)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        extract(self.lib)
        p = packet(self.lib, item["doi"])
        self.assertEqual((p["pairs"], len(p["echoes"])), ([], 1))
        echo = p["echoes"][0]
        a, b = echo["request"], echo["quote"]
        self.assertEqual(body[a["start"]:a["stop"]], body[b["start"]:b["stop"]])
        self.assertNotIn(answer, body[b["start"]:b["stop"]])
        self.assertEqual(report(self.lib)["totals"].get("issues", 0), 0)
        import_rows(self.lib, [self.row()])
        result = report(self.lib)
        self.assertEqual((result["same_pages"], result["same_anchor"]), (1, 1))

    def test_html_escapes_untrusted_metadata_and_no_blind_items(self):
        items = self.load((0, 2))
        x = self.row()
        raw = "</script><script>document.title='bad'</script>"
        x.update(title=raw, possible_concern="=cmd")
        import_rows(self.lib, [x])
        report(self.lib)
        output = self.lib.work / "reports"
        for file in ("synthesis.md", "cases.html", "issues.jsonl", "candidates.jsonl", "queue.csv"):
            content = (output / file).read_text()
            self.assertNotIn(items[1]["doi"], content)
        html = (output / "cases.html").read_text()
        self.assertNotIn(raw, html)
        data = json.loads(html.split('id="data">')[1].split("</script>")[0])
        self.assertEqual(data["items"][0]["title"], raw)
        self.assertTrue(all(e["link"].startswith("../") for e in data["items"][0]["events"]))

    def test_baseline_is_stable_for_new_and_reused_material(self):
        item = fixture(self.inbox, 0)
        initial = self.lib.work / "baseline/download_queue.csv"
        initial.parent.mkdir()
        initial.write_text("doi,pmcid\n" + item["doi"] + ",PMC10000\n")
        scan(self.lib)
        first = report(self.lib)["transfer"]
        self.assertEqual((first["existing_dois"], first["new_files"]), (1, 2))
        fixture(self.inbox, 1)
        scan(self.lib)
        later = report(self.lib)["transfer"]
        self.assertEqual((later["baseline"], later["new_dois"], later["new_files"]), (1, 1, 4))
        scan(self.lib)
        self.assertEqual(later, report(self.lib)["transfer"])

    def test_failed_file_and_missing_metadata_are_not_review(self):
        item = fixture(self.inbox, 0)
        home = folder(self.inbox, item)
        item["files"][1].update(status="failed")
        save(home / "metadata.json", item)
        scan(self.lib)
        self.assertEqual(report(self.lib)["coverage"], {"publication_only": 1})
        self.assertEqual(allocate(self.lib, "fixed-fixture", 20), {})
        (home / "metadata.json").unlink()
        scan(self.lib)
        self.assertEqual(report(self.lib)["coverage"], {"neither": 1})
        self.assertEqual(self.value("SELECT blocked FROM papers"), 1)

    @unittest.skipUnless(find_spec("pypdfium2"), "Optional PDF reader / 可选 PDF 工具")
    def test_pdf(self):
        fixture(self.inbox, 0, use_pdf=True)
        scan(self.lib)
        allocate(self.lib, "fixed-fixture", 20)
        self.assertEqual(extract(self.lib)["pages"], 2)
        self.assertEqual(import_rows(self.lib, [self.row()])["events"], 3)
        self.assertEqual(report(self.lib)["candidate_links"], 1)

    @unittest.skipUnless(find_spec("openpyxl"), "Optional Excel reader / 可选 Excel 工具")
    def test_workbook_and_progress(self):
        import openpyxl
        book = openpyxl.Workbook()
        page = book.active
        page.title = "文章清单"
        page.append(["preface"])
        page.append(["序号", "文章名称", "期刊", "首次在线日期", "DOI"])
        page.append([1, "My example", "Synthetic", "2025-01-01", "10.9999/A"])
        book.save(self.inbox / "list.xlsx")
        p = self.inbox / "progress/download_status.csv"
        p.parent.mkdir()
        p.write_text("doi,status\n10.9999/b,ok\n")
        scan(self.lib)
        self.assertEqual(self.value("SELECT title FROM papers WHERE doi='10.9999/a'"), "My example")
        self.assertEqual(self.value("SELECT count(*) FROM findings"), 2)


if __name__ == "__main__":
    unittest.main()
