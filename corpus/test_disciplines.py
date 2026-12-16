"""Check classification through import, grouping, packet export and lookup. / 学科流转回归。"""
import csv
import json
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

from .benchmark import fixture, simulated_rows
from .disciplines import fields, lookup
from .extract import extract
from .issues import import_rows, prepare
from .reports import report
from .review import packet
from .scan import allocate, scan
from .store import Library
from .view import records


class Disciplines(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()
        self.lib = Library(self.root, self.root / "work", self.inbox)
        self.addCleanup(self.lib.close)
        self.catalog = self.inbox / "catalog.csv"
        self.out = self.lib.work / "reports"
        self.db = self.lib.db

    def read(self, name):
        with (self.out / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_four_paper_roundtrip_twice(self):
        self.catalog.write_text("doi,title,disciplines,journal,article_type,study_design\n"
                                "10.9999/a,Images,医学;计算机科学,Example Journal,Article,External validation\n"
                                "10.9999/b,Fields,农学;工程,Example Journal,Article,Field comparison\n"
                                "10.9999/c,Review,药学,Example Research,Review,Systematic review\n"
                                "10.9999/d,Pending,,Example Research,Article,\n", encoding="utf-8-sig")
        original = self.catalog.read_bytes()
        for turn in range(2):
            self.assertEqual(scan(self.lib)["papers"], 4)
            stats = report(self.lib)
            self.assertEqual((stats["articles"], stats["labelled"], stats["unlabelled"]), (4, 3, 1))
            result = lookup.read_catalog(self.out / "inventory.csv")
            self.assertEqual(len(result), 4)
            self.assertEqual(len(lookup.select(result, unlabelled=True)), 1)
            self.assertEqual(len(lookup.select(result, journal="Example Journal", article_type="Articles")), 2)
            hit, = lookup.select(result, ["Medicine", "计算机科学"], "example journal", "Article", study="validation")
            self.assertEqual(hit["doi"], "10.9999/a")
            self.assertEqual(sum(bool(p["study"]) for p in result), 3)
            self.assertEqual(len(lookup.select(result, basis="source")), 3)
            self.assertEqual(self.catalog.read_bytes(), original)
            if not turn:
                first = (self.out / "inventory.csv").read_bytes()
            else:
                self.assertEqual(first, (self.out / "inventory.csv").read_bytes())

    def test_metadata_aliases_merge_without_journal_guess(self):
        item = fixture(self.inbox, 0)
        meta, = self.inbox.rglob("metadata.json")
        item["学科分类"] = ["医学；Medicine", "计算机科学"]
        meta.write_text(json.dumps(item))
        self.catalog.write_text("论文DOI,学科,discipline,期刊名称\nhttps://doi.org/10.9999/SYNTHETIC-0,"
                                "医学、计算机,Planetary sciences,Synthetic 0\n10.9999/other,,,Nature Medicine\n",
                                encoding="utf-8")
        scan(self.lib)
        tags = fields(self.db)
        self.assertCountEqual(tags[item["doi"]]["disciplines"], ["医学", "计算机科学", "Planetary sciences"])
        self.assertEqual(tags["10.9999/other"]["disciplines"], [])
        self.assertEqual(report(self.lib)["labelled"], 1)
        self.assertEqual(len(self.read("discipline-sources.csv")), 5)

    @unittest.skipUnless(find_spec("openpyxl"), "Optional XLSX reader")
    def test_xlsx_chinese_columns(self):
        import openpyxl
        book = openpyxl.Workbook()
        page = book.active
        page.title = "文章清单"
        page.append(["标题行"])
        page.append(["论文DOI", "学科分类", "期刊", "文章类型", "研究设计"])
        page.append(["10.9999/workbook", "Agriculture|Engineering", "Example", "Review", "SR"])
        book.save(self.inbox / "example.xlsx")
        book.close()
        scan(self.lib)
        report(self.lib)
        hit, = lookup.select(lookup.read_catalog(self.out / "inventory.csv"), ["农学", "工程"], "Example", "Review",
                             study="sr")
        self.assertEqual(hit["doi"], "10.9999/workbook")

    def test_sources_manual_overrides_and_duplicate_conflict(self):
        self.catalog.write_text("doi,discipline,discipline_basis\n10.9999/a,医学,\n10.9999/b,农学,inferred\n"
                                "10.9999/c,Engineering,manual\n10.9999/d,统计学,provisional\n", encoding="utf-8")
        path = self.lib.work / "disciplines.csv"
        path.write_text("doi,disciplines,discipline_basis\n10.9999/a,统计学,inferred\n10.9999/b,药学;工程,manual\n"
                        "10.9999/d,计算机科学,inferred\n10.9999/ghost,医学,manual\n", encoding="utf-8")
        self.assertEqual(scan(self.lib)["papers"], 4)
        self.assertEqual(report(self.lib)["discipline_basis"], {"source": 2, "manual": 1, "inferred": 1})
        current = fields(self.db)
        self.assertEqual(current["10.9999/a"]["disciplines"], ["医学"])
        self.assertCountEqual(current["10.9999/b"]["disciplines"], ["药学", "工程"])
        self.assertEqual(current["10.9999/d"]["disciplines"], ["计算机科学"])
        self.assertEqual(len(self.read("discipline-sources.csv")), 8)
        self.assertCountEqual([r["reason"] for r in self.read("findings.csv")],
                              ["external_manual_label", "unmatched_discipline_doi"])
        with path.open("a", encoding="utf-8") as stream:
            stream.write("10.9999/b,医学,manual\n")
        with self.assertRaisesRegex(ValueError, "Conflicting manual"):
            scan(self.lib)
        self.assertEqual(fields(self.db), current)

    def test_bad_input_and_malformed_headers(self):
        self.catalog.write_text("doi,学科,学科依据\n10.9999/a,=SUM(A3),\n10.9999/b,医学,unclear\n", encoding="utf-8")
        scan(self.lib)
        self.assertEqual(report(self.lib)["unlabelled"], 2)
        self.assertCountEqual([r["reason"] for r in self.read("findings.csv")],
                              ["invalid_discipline", "invalid_discipline_basis"])
        for text in ("doi,DOI,学科\n", "doi,学科\n10.9999/a,医学,农学\n"):
            self.catalog.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                scan(self.lib)
            self.assertEqual(report(self.lib)["articles"], 2)

    def test_issue_groups_view_packet_and_exclusions(self):
        for n in range(8):
            fixture(self.inbox, n)
        self.catalog.write_text("doi,学科,研究设计\n" + "".join(
            f"10.9999/synthetic-{n},医学;工程;Medicine,外部验证\n" for n in range(8)), encoding="utf-8")
        scan(self.lib)
        split = allocate(self.lib, "fixed-fixture", 20)
        self.assertGreater(split["holdout"], 0)
        extract(self.lib)
        prepare(self.lib)
        import_rows(self.lib, simulated_rows(self.lib))
        result = report(self.lib)
        n = split["development"]
        self.assertEqual((result["totals"]["papers"], result["totals"]["issues"]), (n, n))
        self.assertEqual(result["reviewed_disciplines"], {"医学": n, "工程": n})
        self.assertEqual(sum(int(r["papers"]) for r in self.read("patterns.csv") if r["dimension"] == "discipline"), 2*n)
        cards = list(records(self.lib, {}))
        self.assertEqual(len(cards), n)
        self.assertCountEqual(cards[0]["disciplines"], ["医学", "工程"])
        self.assertEqual(packet(self.lib, cards[0]["doi"])["discipline_basis"], "source")
        self.assertTrue(all(json.loads(line)["paper"]["disciplines"] == cards[0]["disciplines"]
                            for line in (self.out / "issues.jsonl").read_text(encoding="utf-8").splitlines()))
        self.assertIn('id="discipline"', (self.out / "cases.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
