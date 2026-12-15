"""Test the two helpers in a locally built ZIP. / 验证本机构建包内的两个工具。"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STRICT = "http://purl.oclc.org/ooxml/wordprocessingml/main"


def load_helper(package, dest, name):
    member = "academic-response/scripts/" + name + ".py"
    contents = (package / member).read_bytes() if isinstance(package, Path) else package.read(member)
    if contents != (ROOT / member).read_bytes():
        raise ValueError("Use a matching local build. / 请使用与本地源码一致的构建包。")
    path = dest / (name + ".py")
    path.write_bytes(contents)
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
    global work, pc, dx
    temp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    work = Path(temp.name)
    if __name__ == "__main__" and archive_path is not None:
        with ZipFile(archive_path) as archive:
            pc = load_helper(archive, work, "percentage_counts")
            dx = load_helper(archive, work, "docx_evidence")
    else:
        # Also allow running the suite on the working tree. / 支持在工作目录直接运行测试。
        pc = load_helper(ROOT, work, "percentage_counts")
        dx = load_helper(ROOT, work, "docx_evidence")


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
        original = path.read_bytes()
        got = run_cli(dx, path, "--find", "BEFORE")
        self.assertEqual(path.read_bytes(), original)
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
