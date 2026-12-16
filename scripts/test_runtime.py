"""Run the source helpers or a verified, extracted package. / 测试源码或已核对解压的运行包。"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from itertools import product
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STRICT = "http://purl.oclc.org/ooxml/wordprocessingml/main"


def load_helper(folder, name):
    path = folder / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_cli(module, *args, ok=True):
    result = subprocess.run([sys.executable, "-B", module.__file__, *map(str, args)],
                            cwd=work, text=True, capture_output=True, timeout=15)
    if ok:
        if result.returncode:
            raise AssertionError(result.stderr)
        return json.loads(result.stdout)
    if result.returncode != 2 or result.stdout or "Traceback" in result.stderr:
        raise AssertionError(result)


def setUpModule():
    global work, pc, dx, skill
    temp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    work = Path(temp.name)
    skill = ROOT / "academic-response"
    if __name__ == "__main__" and archive_path is not None:
        from build_skill import unpack_verified
        skill = unpack_verified(archive_path, work / "verified")
        print("Running verified ZIP / 正在运行已核对的解压包", flush=True)
    pc = load_helper(skill, "percentage_counts")
    dx = load_helper(skill, "docx_evidence")


class Portability(unittest.TestCase):
    def test_skill_discovery_without_app_metadata(self):
        source = skill / "SKILL.md"
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / source.parent.name
            folder.mkdir()
            entry = folder / source.name
            entry.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            # A minimal client only reads the two plain, single-line YAML fields.
            preamble, header, body = entry.read_text(encoding="utf-8").split("---\n", 2)
            self.assertEqual(preamble, "")
            rows = [line.split(": ", 1) for line in header.splitlines() if line.strip()]
            fields = dict(rows)
            self.assertEqual(len(rows), len(fields))
            self.assertEqual(fields["name"], folder.name)
            self.assertRegex(folder.name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertLessEqual(len(folder.name), 64)
            self.assertTrue(1 <= len(fields["description"].strip()) <= 1024)
            self.assertNotIn("allowed-tools", fields)
            self.assertTrue(body.strip())

    def test_copyable_prompts_work_without_repository_paths(self):
        guide = skill / "references" / "chat.md"
        sections = re.split(r"^## (English|中文)$", guide.read_text(encoding="utf-8"), flags=re.M)
        self.assertEqual(sections[1::2], ["English", "中文"])
        for section, script in zip(sections[2::2], (r"[a-zA-Z]{3}", r"[一-鿿]{2}")):
            blocks = re.findall(r"^```text\n(.*?)^```$", section, re.M | re.S)
            self.assertEqual(len(blocks), 1)
            prompt = blocks[0].strip()
            self.assertRegex(prompt, script)
            self.assertNotRegex(prompt, r"https?://|\$academic-response|SKILL\.md|(?:scripts|references)/")


class Counts(unittest.TestCase):
    def test_nearest_rounding_against_decimal_enumeration(self):
        # Enumerate every count independently, including exact ties. / 逐个枚举真实计数，包含恰好为中点的情形。
        for rule, rounding in (("half-up", ROUND_HALF_UP), ("half-even", ROUND_HALF_EVEN)):
            for n in (1, 3, 8, 16, 20, 47, 80, 127, 200, 400, 2000):
                for places in (0, 1, 2):
                    unit = Decimal(1).scaleb(-places)
                    expected = {}
                    for k in range(n + 1):
                        value = (Decimal(100 * k) / n).quantize(unit, rounding=rounding)
                        expected.setdefault(value, [k, k])[1] = k
                    for value in set(expected) | {v + unit for v in expected if v < 100}:
                        self.assertEqual(pc.bounds(str(value), n, rule), expected.get(value),
                                         (rule, n, value))

    def test_unknown_ties_and_precision(self):
        self.assertEqual(pc.bounds("4.8%", 10000), [475, 485])
        self.assertEqual(pc.bounds("4.80", 10000), [480, 480])
        self.assertEqual(pc.bounds("0", 200), [0, 1])
        self.assertEqual(pc.bounds("100", 200), [199, 200])
        self.assertEqual(pc.bounds("50.00", 10**18)[0], 499950000000000000)

    def test_range_relationships(self):
        self.assertEqual(pc.compare([0, 1], [1, 2]), ("unresolved", [1, 1]))
        self.assertEqual(pc.compare([2, 2], [2, 2]), ("same", [2, 2]))
        self.assertEqual(pc.compare([2, 2], [3, 4]), ("different", None))
        self.assertEqual(pc.compare(pc.bounds("25", 3), [1, 1]), ("incompatible", None))

    def test_known_counts_and_input_errors(self):
        self.assertIsNone(pc.bounds("30", 10, count=4))
        self.assertEqual(pc.bounds("4.8", 10000, count=479), [479, 479])
        for bad in ("", "1e2", "2.5 per 100", "100.01", "-1", "NaN", "infinity", "."):
            with self.assertRaises(ValueError):
                pc.bounds(bad, 8)
        for n, k in ((-1, 0), (0, 0), (100, -1), (10, 11)):
            with self.assertRaises(ValueError):
                pc.bounds("0", n, count=k)

    def test_public_cli(self):
        test = run_cli(pc, "4.8", 10000, "4.7", 10100)
        self.assertEqual((test["status"], test["shared_range"]), ("unresolved", [475, 479]))
        self.assertEqual(run_cli(pc, "4.8", 10000, "4.7", 10100, "--old-count", 480,
                                 "--ties", "half-up")["status"], "different")
        run_cli(pc, "0", 0, "5", 500, ok=False)


def record(body, ns=W):
    path = work / "working copy.docx"
    with ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>')
        z.writestr("word/header1.xml", "header only")
    return path


class Revisions(unittest.TestCase):
    def test_unknown_inline_content_separates_numbers_in_all_readings(self):
        for ns in (W, STRICT):
            math = ("http://schemas.openxmlformats.org/officeDocument/2006/math" if ns == W else
                    "http://purl.oclc.org/ooxml/officeDocument/math")
            gaps = ["<w:tab/>", "<w:ptab/>", "<w:sym/>", "<w:drawing><w:t>0</w:t></w:drawing>",
                    "<w:footnoteReference/>", "<w:endnoteReference/>", "<w:pict/>", "<w:object/>",
                    f'<m:oMath xmlns:m="{math}"><m:r><m:t>±</m:t></m:r></m:oMath>',
                    f'<m:oMathPara xmlns:m="{math}"><w:r><w:t>0</w:t></w:r></m:oMathPara>']
            for gap in gaps:
                with self.subTest(ns=ns, gap=gap):
                    path = record('<w:p><w:r><w:t>1</w:t>' + gap + '<w:t>2.45</w:t></w:r>'
                                  '<w:ins><w:r><w:t>%</w:t></w:r></w:ins>'
                                  '<w:r><w:rPr><w:strike/></w:rPr><w:t>old</w:t></w:r></w:p>', ns)
                    result = dx.inspect(path, ["12.45", "102.45", "2.45", "2.45%"])
                    row, = result["matches"]
                    self.assertEqual(row["matched_in"], {"2.45": ["current", "before_changes"], "2.45%": ["current"]})
                    self.assertNotIn("12.45", row["without_strikes"])
                    if gap in ("<w:tab/>", "<w:ptab/>"):
                        self.assertEqual(row["text"], "1\t2.45%old")
                    else:
                        self.assertIn("embedded_content_skipped", result["warnings"])
                        self.assertIn("unread", row["spans"][1]["marks"])

    def test_opaque_regions_are_not_alternate_sources_of_text(self):
        for block in (False, True):
            part = "<w:p>{}</w:p>" if block else "{}"
            choice = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
                      '<mc:Choice>' + part.format("<w:r><w:t>7</w:t></w:r>") + '</mc:Choice>'
                      '<mc:Fallback>' + part.format("<w:r><w:t>8</w:t></w:r>") +
                      '</mc:Fallback></mc:AlternateContent>')
            path = record(choice if block else f"<w:p><w:r><w:t>3</w:t>{choice}<w:t>4</w:t></w:r></w:p>")
            result = dx.inspect(path, ["7", "8", "78", "34"])
            self.assertFalse(result["matches"])
            self.assertIn("embedded_content_skipped", result["warnings"])
            self.assertEqual(result["paragraphs_scanned"], int(not block))

    def test_gap_respects_tracked_removal_and_survives_strike_cleanup(self):
        gap = "<w:r><w:rPr><w:strike/></w:rPr><w:t>old</w:t><w:sym/></w:r>"
        for wrapper, expected in (("del", ["current"]), ("ins", ["before_changes"]), ("", [])):
            middle = f"<w:{wrapper}>{gap}</w:{wrapper}>" if wrapper else gap
            path = record("<w:p><w:r><w:t>9</w:t></w:r>" + middle + "<w:r><w:t>2</w:t></w:r></w:p>")
            row, = dx.inspect(path, ["9", "92"])["matches"]
            self.assertEqual(row["matched_in"].get("92", []), expected)

    def test_fields_and_layout_do_not_join_values_after_strike_removal(self):
        for ns in (W, STRICT):
            for gap in ("<w:ptab/>", "<w:tab/>", "<w:br/>", '<w:fldChar w:fldCharType="begin"/>',
                        "<w:instrText>UNREAD</w:instrText>"):
                path = record('<w:p><w:r><w:t>1</w:t></w:r><w:r><w:rPr><w:strike/></w:rPr>'
                              f'<w:t>6</w:t>{gap}</w:r><w:r><w:t>7%</w:t></w:r></w:p>', ns)
                self.assertFalse(dx.inspect(path, ["17%", "167%", "UNREAD"])["matches"])
            path = record('<w:p><w:r><w:t>1</w:t></w:r><w:fldSimple w:instr="UNREAD">'
                          '<w:r><w:t>24</w:t></w:r></w:fldSimple><w:r><w:t>5</w:t></w:r></w:p>', ns)
            row, = dx.inspect(path, ["1245", "124", "245", "24", "UNREAD"])["matches"]
            self.assertEqual(row["matched_in"], {"24": ["current"]})

    def test_no_join_across_256_revision_combinations(self):
        """Both namespaces, four marks, both orders, split runs and four containers."""
        def runs(value, split=False, mark="", deleted=False):
            tag = "delText" if deleted else "t"
            props = f"<w:rPr><w:{mark}/></w:rPr>" if mark else ""
            return "".join(f"<w:r>{props}<w:{tag}>{t}</w:{tag}></w:r>" for t in (value if split else [value]))

        cases = product((W, STRICT), ("del", "moveFrom", "strike", "dstrike"), (False, True),
                        (False, True), (False, True), ("body", "table", "control", "link"))
        count = 0
        for ns, mark, reverse, split1, split2, where in cases:
            tracked = mark in ("del", "moveFrom")
            a = runs("18.4", split1, "" if tracked else mark, mark == "del")
            b = runs("16.8", split2)
            if tracked:
                other = "ins" if mark == "del" else "moveTo"
                a, b = f"<w:{mark}>{a}</w:{mark}>", f"<w:{other}>{b}</w:{other}>"
            inner = runs("均值 Mean = ") + (b + a if reverse else a + b) + runs(" kg") + runs("内部核查", True, "vanish")
            if where == "link":
                inner = f"<w:hyperlink>{inner}</w:hyperlink>"
            xml = f"<w:p>{inner}</w:p>"
            if where == "table":
                xml = f"<w:tbl><w:tr><w:tc>{xml}</w:tc></w:tr></w:tbl>"
            if where == "control":
                xml = f"<w:sdt><w:sdtContent>{xml}</w:sdtContent></w:sdt>"
            path = record(xml, ns)
            original = path.stat().st_size
            expected = {"18.4": ["before_changes" if tracked else "strike"], "16.8": ["current"],
                        "内部核查": ["hidden"], "均值 MEAN = 16.8 kg": ["current" if tracked else "without_strikes"]}
            if tracked:
                expected["均值 Mean = 18.4 kg"] = ["before_changes"]
            terms = list(expected) + ["18.416.8", "16.818.4", "header only", " kg内部核查", "16.8"]
            row, = dx.inspect(path, terms)["matches"]
            self.assertEqual(row["matched_in"], expected)
            self.assertEqual(row.get("table_row_cell"), [1, 1, 1] if where == "table" else None)
            self.assertEqual(row.get("without_strikes", row["text"]), "均值 Mean = 16.8 kg")
            self.assertEqual(path.stat().st_size, original)
            count += 1
        self.assertEqual(count, 256)

    def test_search_distinguishes_versions_without_joining_them(self):
        path = record("""<w:p><w:r><w:t>Cost </w:t></w:r>
        <w:del><w:r><w:delText>72</w:delText></w:r></w:del>
        <w:ins><w:r><w:t>6</w:t></w:r><w:r><w:t>9</w:t></w:r></w:ins>
        <w:r><w:t> cents</w:t></w:r></w:p>""")
        item, = run_cli(dx, path, "--find", "72", "--find", "69",
                        "--find", "Cost 72 CENTS", "--find", "7269", "--find", "Cost")["matches"]
        self.assertEqual(item["text"], "Cost 69 cents")
        self.assertEqual(item["matched_in"], {"72": ["before_changes"], "69": ["current"],
                                             "Cost 72 CENTS": ["before_changes"],
                                             "Cost": ["current", "before_changes"]})
        self.assertFalse(dx.inspect(path, ["7269"])["matches"])
        self.assertNotIn("matched_in", dx.inspect(path)["matches"][0])
        run_cli(dx, path, "--find", "", ok=False)

    def test_search_separates_strike_from_tracked_and_hidden_text(self):
        path = record("""<w:p><w:r><w:t>Cost </w:t></w:r>
        <w:r><w:rPr><w:strike/></w:rPr><w:t>72</w:t></w:r>
        <w:r><w:t>69</w:t></w:r><w:r><w:rPr><w:vanish/></w:rPr><w:t>memo</w:t></w:r>
        <w:r><w:t> cents</w:t></w:r></w:p>""", STRICT)
        item, = dx.inspect(path, ["72", "69", "7269", "memo", "69memo", "Cost 69 cents"])["matches"]
        self.assertEqual(item["matched_in"], {"72": ["strike"], "69": ["current"],
                                             "memo": ["hidden"], "Cost 69 cents": ["without_strikes"]})
        self.assertEqual(item["without_strikes"], "Cost 69 cents")
        self.assertFalse(dx.inspect(path, ["7269", "69memo"])["matches"])

    def test_search_tracks_movements_and_prior_strikes(self):
        path = record("""<w:p><w:moveFrom><w:r><w:t>west</w:t></w:r></w:moveFrom>
        <w:moveTo><w:r><w:t>east</w:t></w:r></w:moveTo>
        <w:del><w:r><w:rPr><w:dstrike/></w:rPr><w:delText>old</w:delText></w:r></w:del></w:p>""")
        item, = dx.inspect(path, ["west", "east", "old", "westeast"])["matches"]
        self.assertEqual(item["matched_in"], {"west": ["before_changes"], "east": ["current"],
                                             "old": ["before_strike"]})

    def test_direct_marks_and_breaks(self):
        path = record("""<w:p/><w:p><w:r><w:t>One</w:t><w:br/><w:t>Two</w:t><w:tab/></w:r>
        <w:r><w:rPr><w:strike/></w:rPr><w:t>before</w:t></w:r>
        <w:r><w:rPr><w:dstrike/></w:rPr><w:t>?</w:t></w:r>
        <w:r><w:rPr><w:strike w:val="false"/></w:rPr><w:t>after</w:t></w:r></w:p>""")
        original = path.stat().st_size
        got = run_cli(dx, path, "--find", "BEFORE")
        self.assertEqual(path.stat().st_size, original)
        self.assertEqual(got["paragraphs_scanned"], 2)
        only, = got["matches"]
        self.assertEqual(only["paragraph"], 2)
        self.assertEqual(only["text"], "One\nTwo\tbefore?after")
        self.assertEqual(only["without_strikes"], "One\nTwo\tafter")
        self.assertEqual(only["spans"][1]["marks"], ["strike"])

    def test_tracked_and_hidden(self):
        path = record("""<w:p><w:del><w:r><w:delText>old</w:delText></w:r></w:del>
        <w:ins><w:r><w:t>new</w:t></w:r></w:ins>
        <w:moveFrom><w:r><w:t>from</w:t></w:r></w:moveFrom>
        <w:moveTo><w:r><w:t>to</w:t></w:r></w:moveTo>
        <w:r><w:rPr><w:vanish/></w:rPr><w:t>private</w:t></w:r></w:p>""", STRICT)
        got, = dx.inspect(path, ["old"])["matches"]
        self.assertEqual(got["text"], "newto")
        self.assertEqual([s["marks"] for s in got["spans"]],
                         [["deleted"], ["added"], ["moved_out"], ["moved_in"], ["hidden"]])
        self.assertFalse(dx.inspect(path, ["header only"])["matches"])

    def test_nested_tables_and_deleted_row(self):
        path = record("""<w:tbl><w:tr><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p>
        <w:tbl><w:tr><w:tc><w:p/></w:tc></w:tr></w:tbl></w:tc><w:tc>
        <w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc></w:tr>
        <w:tr><w:trPr><w:del/></w:trPr><w:tc><w:p><w:r><w:t>gone</w:t></w:r></w:p></w:tc></w:tr></w:tbl>""")
        got = dx.inspect(path)["matches"]
        self.assertEqual([r["table_row_cell"] for r in got],
                         [[1, 1, 1], [2, 1, 1], [1, 1, 2], [1, 2, 1]])
        self.assertEqual(got[-1]["text"], "")
        self.assertEqual(got[-1]["spans"][0]["marks"], ["deleted"])

    def test_warning_for_unrendered_elements(self):
        path = record("""<w:p><w:fldSimple/><w:r><w:drawing><w:t>box</w:t></w:drawing></w:r>
            <w:r><w:t>visi</w:t></w:r><w:r><w:t>ble</w:t></w:r></w:p>""")
        got = dx.inspect(path, ["visible", "absent"])
        self.assertEqual(got["matches"][0]["text"], "visible")
        self.assertEqual(len(got["warnings"]), 2)

    def test_table_cell_changes(self):
        path = record("""<w:tbl><w:tr>
          <w:tc><w:tcPr><w:cellDel/></w:tcPr><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc>
          <w:tc><w:tcPr><w:cellIns/></w:tcPr><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc>
        </w:tr></w:tbl>""")
        result = dx.inspect(path)
        first, second = result["matches"]
        self.assertEqual((first["text"], second["text"]), ("", "B"))
        self.assertEqual(second["spans"][0]["marks"], ["added"])
        self.assertTrue(result["warnings"])

    def test_reject_unreadable_documents(self):
        path = work / "bad.docx"
        for content in ("<oops/>", "<!DOCTYPE body><body/>", "<bad"):
            with ZipFile(path, "w") as f:
                f.writestr("word/document.xml", content)
            run_cli(dx, path, ok=False)
        path.write_bytes(b"bad zip")
        run_cli(dx, path, ok=False)


if __name__ == "__main__":
    archive_path = sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1].endswith(".zip") else None
    unittest.main()
