"""Fictional figure revisions and export checks. / 用虚构图件测试改图和导出检查。"""
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "academic-response"


def helper(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = helper("figure_check")
editor = helper("figure_edits")
data_check = helper("figure_data")
lookup = helper("case_lookup")


class Example(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def source(self, name, text):
        path = self.folder / name
        with path.open("w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        return path

    def cli(self, tool, *args, payload=None, error=False):
        data = payload if isinstance(payload, str) else json.dumps(payload)
        result = subprocess.run([sys.executable, "-I", "-B", tool.__file__, *map(str, args)],
                                input=data, text=True, capture_output=True, cwd=self.folder, timeout=20)
        self.assertNotIn("Traceback", result.stderr)
        for tag in ("private_marker", "R2-personal", "SecretGroup", "confidential_title"):
            self.assertNotIn(tag, result.stdout + result.stderr)
        if error:
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)


def edit(old, new, name="plot.R", panel="private_marker"):
    return dict(file=name, point="R2-personal", panel=panel, old=old, new=new)


class SourceEdits(Example):
    def test_guide_examples_and_preview(self):
        guide = (SKILL / "references/figures.md").read_text(encoding="utf-8")
        blocks = re.findall(r"\x60{3}json\n(.*?)\x60{3}", guide, re.S)
        self.assertEqual(len(blocks), 2)
        plot = self.source("plot.py", "x = [0.42, 0.77]\nax.set_ylabel('Delay (ms)')\n")
        caption = self.source("caption.txt", "b, Delay in milliseconds.")
        for i, block in enumerate(blocks):
            target = self.folder / f"draft{i}"
            result = self.cli(editor, plot, caption, payload=block)
            self.assertEqual(result["mode"], "preview")
            self.assertEqual([e["original_line"] for e in result["edits"]], [2, 1])
            self.assertEqual({p.name for p in self.folder.iterdir()}, {"plot.py", "caption.txt"} | {f"draft{j}" for j in range(i)})
            result = self.cli(editor, plot, caption, "--out-dir", target, payload=block)
            self.assertFalse(result["executed"] or result["export_checked"] or result["scientific_content_verified"])
            self.assertEqual(result["mode"], "copies_written")
            self.assertIn("Delay (s)", (target / plot.name).read_text())
            self.assertIn("in seconds", (target / caption.name).read_text())
            self.assertIn("Delay (ms)", plot.read_text())

    def test_swaps_cross_references_without_cascade_or_quote_changes(self):
        path = self.source("paper.tex", "Referee: Fig. 2a is unclear.\nLoss (Fig. 2a)\nGain (Fig. 2b)\n")
        plan = [edit("Loss (Fig. 2a)", "Loss (Fig. 2b)", path.name),
                edit("Gain (Fig. 2b)", "Gain (Fig. 2a)", path.name, panel="b")]
        result = self.cli(editor, path, "--out-dir", "new", payload=plan)
        lines = (self.folder / "new" / path.name).read_text().splitlines()
        self.assertIn("Fig. 2a", lines[0])
        self.assertTrue(lines[1].endswith("(Fig. 2b)") and lines[2].endswith("(Fig. 2a)"))
        self.assertEqual([e["panel"] for e in result["edits"]], [1, 2])
        self.assertEqual([e["point"] for e in result["edits"]], [1, 1])

    def test_replacements_are_simultaneous(self):
        path = self.source("plot.R", "aa bb")
        outputs, _ = editor.plan_edits([path], [edit("aa", "bb"), edit("bb", "aa")])
        self.assertEqual(outputs[path.name].decode().split(), ["bb", "aa"])

    def test_new_copy_keeps_line_ending_and_utf8(self):
        path = self.source("plot.R", "\ufeff# 第一版\r\nx <- 2\r\ny <- '单位'\r\n")
        result, jobs = editor.plan_edits([path], [edit("y <- '单位'", "y <- '毫米'\n# 仅展示")])
        lines = result[path.name].decode().split("\r\n")
        self.assertEqual(jobs[0]["original_line"], 3)
        self.assertEqual(lines[1:4], ["x <- 2", "y <- '毫米'", "# 仅展示"])
        self.assertTrue(lines[0].startswith("\ufeff"))

    def test_ambiguity_missing_and_overlaps_do_not_write(self):
        path = self.source("plot.R", "aaa label label")
        for plan in ([edit("aa", "m")], [edit("label", "y")], [edit("missing", "y")],
                     [edit("aaa", "x"), edit("aaa label", "z")], [edit("aaa", "aaa")],
                     [edit("aaa", "y"), edit("y", "z")]):
            with self.subTest(plan=plan):
                self.cli(editor, path, "--out-dir", "new", payload=plan, error=True)
                self.assertFalse((self.folder / "new").exists())

    def test_late_conflict_stops_whole_batch(self):
        code = self.source("plot.R", "theme_minimal()")
        text = self.source("prose.md", "Fig. 2a and Fig. 2a")
        plan = [edit("theme_minimal()", "theme_classic()"), edit("Fig. 2a", "Fig. 2b", text.name)]
        self.cli(editor, code, text, "--out-dir", "new", payload=plan, error=True)
        self.assertFalse((self.folder / "new").exists())

    def test_existing_output_and_unknown_files(self):
        code = self.source("plot.R", "private_marker")
        for name in ("../plot.R", "other.R", str(code)):
            with self.assertRaises(ValueError):
                editor.plan_edits([code], [edit("private_marker", "SecretGroup", name)])
        plan = [edit("private_marker", "SecretGroup")]
        self.cli(editor, code, "--out-dir", ".", payload=plan, error=True)
        self.cli(editor, code, "--out-dir", "new", payload=plan)
        self.cli(editor, code, "--out-dir", "new", payload=plan, error=True)
        self.assertIn("private_marker", code.read_text())

    def test_reject_duplicate_keys_invalid_text_and_incomplete_jobs(self):
        code = self.source("plot.R", "abc")
        for payload in ['[{"file":"private_marker","file":"other"}]', "[", '[{"file":"private_marker"}]']:
            self.cli(editor, code, payload=payload, error=True)
        for name, value in (("old", ""), ("new", None), ("panel", " "), ("point", "R2\n3"), ("extra", "x")):
            with self.assertRaises(ValueError):
                editor.plan_edits([code], [dict(edit("abc", "p"), **{name: value})])

    def test_declines_non_sources_duplicates_symlinks_and_mixed_endings(self):
        code = self.source("plot.R", "abc")
        link = self.folder / "link.R"
        link.symlink_to(code)
        for paths in [[code, code], [link], [self.source("data.csv", "abc")],
                      [self.source("mixed.txt", "abc\nx\r\n")], [self.source("source.py", "abc\x00z")]]:
            with self.assertRaises(ValueError):
                editor.plan_edits(paths, [edit("abc", "different", paths[0].name)])

    def test_never_executes_input_code(self):
        code = self.source("graph.py", "open('ran','w').close()\nunits='s'\n")
        self.cli(editor, code, "--out-dir", "new", payload=[edit("units='s'", "units='ms'", code.name)])
        for folder in (self.folder, self.folder / "new"):
            self.assertFalse((folder / "ran").exists())

    def test_does_not_replace_prefix_of_longer_panel_number(self):
        for old, longer in (("Fig. 2", "Fig. 20"), ("Fig. 4", "Fig. 4b"), ("图 3", "图 32")):
            path = self.source("paper.md", "See " + longer + ".")
            with self.assertRaises(ValueError):
                editor.plan_edits([path], [edit(old, "Fig. 5b", path.name)])

    def test_clipped_ranges_suffixes_and_qualified_callouts(self):
        examples = (
            ("Fig. D4", "Fig. D4.c"), ("Fig. B3", "Fig. B3a"), ("Fig. 2", "Fig. 2.3"),
            ("Fig. 6a", "Fig. 6a–d"), ("Fig. 6(a)", "Fig. 6(a) to d"),
            ("Figs. 8", "Figs. 8, 9"), ("Fig. 7", "Fig. 7 (b)"),
            ("Fig. 5", "Fig. 5c"), ("Fig. 5", "Extended Data Fig. 5"),
            ("Figure 2", "Supplementary Figure 2"), ("Fig. 3", "Suppl. Fig. 3"),
            ("图2", "图2（b）"), ("图 3b", "图 3b至f"), ("图2", "图2和3"),
            ("图4a", "补充图4a"), ("图4a", "扩展数据图4a"), ("图6", "图6、7"),
        )
        for old, callout in examples:
            with self.subTest(callout=callout):
                path = self.source("paper.md", "See " + callout + ".")
                with self.assertRaisesRegex(ValueError, "context"):
                    editor.plan_edits([path], [edit(old, "Fig. 42", path.name)])

    def test_parenthesized_ranges_and_wrapped_suffixes_must_be_complete(self):
        for old, full in (("Fig. 2", "Fig. 2(a–c)"), ("Fig. 2", "Fig. 2 (b, c and d)"),
                          ("Fig. 2", "Fig. 2\na–d"), ("Fig. 2b", "Fig. 2b\nand c"),
                          ("Fig. 2(a)", "Fig. 2(a)–(c)"), ("图2", "图2（b、c）"),
                          ("图2", "图2（a至c）"), ("Fig. 2", "Fig. 2 (a and c)")):
            with self.subTest(full=full):
                path = self.source("proof.md", "See " + full + ".")
                with self.assertRaisesRegex(ValueError, "context"):
                    editor.plan_edits([path], [edit(old, "Fig. 5", path.name)])
                outputs, _ = editor.plan_edits([path], [edit(full, "Fig. 5", path.name)])
                self.assertIn("See Fig. 5.", outputs[path.name].decode())

    def test_supplementary_and_mixed_ranges_must_be_complete(self):
        for old, full in (("Fig. S2", "Fig. S2–S3"), ("Fig. 2", "Fig. 2 through 4"),
                          ("图2", "图2、S3"), ("Figs. S3a", "Figs. S3a and S4b"),
                          ("Fig. D4.c", "Fig. D4.c to D6.a")):
            with self.subTest(full=full):
                path = self.source("proof.md", "See " + full + ".")
                with self.assertRaisesRegex(ValueError, "context"):
                    editor.plan_edits([path], [edit(old, "Fig. 8", path.name)])
                outputs, _ = editor.plan_edits([path], [edit(full, "Fig. 8", path.name)])
                self.assertIn("See Fig. 8.", outputs[path.name].decode())

    def test_parenthetical_sample_size_and_prose_are_not_panel_ranges(self):
        for tail in (" (n = 13)", " (adjusted means)", " and the table", " and Fig. 3"):
            path = self.source("main.md", "See Fig. 2" + tail + ".")
            outputs, _ = editor.plan_edits([path], [edit("Fig. 2", "Fig. 7", path.name)])
            self.assertIn("Fig. 7" + tail, outputs[path.name].decode())

    def test_complete_callout_preserves_scope_and_quote(self):
        path = self.source("proof.md", "Reviewer: Fig. D4.c\nSee Extended Data Fig. D4.c and Fig. 4a–c.\n如图2所示。")
        plan = [edit("Extended Data Fig. D4.c", "Supplementary Fig. 1b", path.name),
                edit("Fig. 4a–c", "Figs. 4a and 6b–c", path.name), edit("图2", "图8", path.name)]
        changed, _ = editor.plan_edits([path], plan)
        lines = changed[path.name].decode().splitlines()
        self.assertEqual(lines[0], "Reviewer: Fig. D4.c")
        self.assertIn("Supplementary Fig. 1b and Figs. 4a and 6b–c.", lines[1])
        self.assertEqual(lines[2], "如图8所示。")


class VectorLabels(Example):
    def plot(self, inner):
        return self.source("panel.svg", '<svg xmlns="http://www.w3.org/2000/svg">' + inner + '</svg>')

    def test_only_label_changes_and_xml_is_escaped(self):
        path = self.plot('<g id="axes"><path d="M 1 2 L 3 4"/><text x="8">组别</text>'
                         '<text x="3" y="8">A &amp; B &gt; 1</text><title>A &amp; B &gt; 1</title></g>')
        plan = [edit("A & B > 1", "A < B & C", path.name), edit("组别", "分组", path.name)]
        self.cli(editor, path, "--out-dir", "new", payload=plan)
        root = ElementTree.parse(self.folder / "new" / path.name)
        self.assertEqual(root.find(".//{*}path").get("d"), "M 1 2 L 3 4")
        self.assertEqual(root.find(".//{*}title").text, "A & B > 1")
        texts = root.findall(".//{*}text")
        self.assertEqual([e.text for e in texts], ["分组", "A < B & C"])
        self.assertEqual(texts[1].attrib, {"x": "3", "y": "8"})

    def test_repeated_svg_text_can_be_edited_in_one_verified_group(self):
        path = self.plot('<g id="plot"><g id="a"><text>Delay (ms)</text></g>'
                         '<g id="private_marker"><g><text>Delay (ms)</text></g></g></g>')
        job = dict(edit("Delay (ms)", "Delay (s)", path.name, "b"), svg_id="private_marker")
        report = self.cli(editor, path, "--out-dir", "edited", payload=[job])
        self.assertTrue(report["edits"][0]["svg_id_matched"])
        root = ElementTree.parse(self.folder / "edited" / path.name)
        self.assertEqual([t.text for t in root.findall(".//{*}text")], ["Delay (ms)", "Delay (s)"])
        self.assertEqual([t.text for t in ElementTree.parse(path).findall(".//{*}text")],
                         ["Delay (ms)", "Delay (ms)"])

    def test_two_svg_text_ids_target_same_label_without_a_cascade(self):
        path = self.plot('<g id="a"><text id="first">T</text><text id="last">T</text></g>')
        jobs = [dict(edit("T", value, path.name), svg_id=key)
                for key, value in (("last", "A & B"), ("first", "TT"))]
        outputs, _ = editor.plan_edits([path], jobs)
        root = ElementTree.fromstring(outputs[path.name])
        self.assertEqual([t.text for t in root.findall(".//{*}text")], ["TT", "A & B"])

    def test_svg_no_matching_id_never_falls_back_to_another_panel(self):
        path = self.plot('<g id="a"><text>Only A</text></g>'
                         '<g id="b"><text>Only B</text><path id="line" d="M1 1 L2 2"/></g>')
        job = edit("Only A", "Wrong", path.name, "b")
        for extra in ({}, {"svg_id": "b"}, {"svg_id": "private_marker"}, {"svg_id": "line"},
                      {"svg_id": " a "}, {"svg_id": 1}, {"svg_id": ""}, {"svg_id": "a", "index": "1"}):
            with self.subTest(extra=extra):
                self.cli(editor, path, "--out-dir", "unused", error=True,
                         payload=[dict(edit("Only B", "First", path.name), svg_id="b"), dict(job, **extra)])
                self.assertFalse((self.folder / "unused").exists())

    def test_svg_ambiguous_scope_or_non_svg_selector_stops(self):
        for markup in ('<g id="a"><text>T</text><text> T </text></g>',
                       '<g id="a"><text>T</text></g><g id="a"><text>Other</text></g>',
                       '<g id="a"><text>T</text></g><script/>',
                       '<g id="a"><text><tspan>T</tspan></text></g>',
                       '<g id="a"><text>T</text></g><use href="#a"/>'):
            path = self.plot(markup)
            with self.subTest(markup=markup), self.assertRaises(ValueError):
                editor.plan_edits([path], [dict(edit("T", "Time", path.name), svg_id="a")])
        path = self.source("caption.txt", "T")
        with self.assertRaises(ValueError):
            editor.plan_edits([path], [dict(edit("T", "Time", path.name), svg_id="a")])

    def test_svg_single_context_preserves_unique_label_workflow(self):
        path = self.plot('<text id="a">T</text><text id="b">D</text>')
        _, rows = editor.plan_edits([path], [edit("T", "Time", path.name)])
        self.assertFalse(rows[0]["svg_id_matched"])

    def test_matplotlib_declaration_and_local_path(self):
        svg = ('<?xml version="1.0" encoding="utf-8" standalone="no"?>\n'
               '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n'
               '<svg xmlns="http://www.w3.org/2000/svg"><defs><path id="dot" d="M1 2 L3 4"/></defs>'
               '<use href="#dot"/><text>Delay (s)</text></svg>')
        path = self.source("panel.svg", svg)
        outputs, _ = editor.plan_edits([path], [edit("Delay (s)", "Time (s)", path.name)])
        self.assertIn("Time (s)", editor.svg_labels(outputs[path.name]))

    def test_never_edits_geometry_partial_nested_or_duplicate_labels(self):
        for inner in ('<text>Mean</text><text>Mean</text>', '<text>Mean (s)</text>',
                      '<text>Mean</text><text><tspan>Me</tspan>an</text>', '<text>Mean</text><text>  Mean </text>',
                      '<text><tspan>Mean</tspan></text>', '<path id="Mean" d="M1 2 L3 4"/>',
                      '<defs><text>Mean</text></defs>', '<text>Me<!--x-->an</text>'):
            path = self.plot(inner)
            with self.assertRaises(ValueError):
                editor.plan_edits([path], [edit("Mean", "Median", path.name)])

    def test_unsupported_active_or_external_elements_are_blocked(self):
        for inner in ('<image href="graphic.png"/>', '<use href="plot.svg#layer"/>',
                      '<script/>', '<style>@import "test"</style>', '<g onclick="noop"/>',
                      '<g style="fill:url(art.svg)"/>', '<foreignObject/>', '<a href="#some"/>',
                      '<g fill="url(art.svg)"/>', '<g xml:base="external/"/>', '<animate/>',
                      '<?xml-stylesheet href="local.css"?>'):
            with self.subTest(inner=inner), self.assertRaises(ValueError):
                path = self.plot(inner + '<text>Delay</text>')
                editor.plan_edits([path], [edit("Delay", "Duration", path.name)])
        for header in ('<!DOCTYPE svg [<!ENTITY x "hello">]>', '<!DOCTYPE svg SYSTEM "file.dtd">',
                       '<?xml version="1.0" encoding="iso-8859-1"?>'):
            with self.assertRaises(ValueError):
                editor.svg_labels((header + '<svg xmlns="http://www.w3.org/2000/svg"/>').encode())


class NumericInputs(Example):
    cols = "panel,series,point,x,y,y_unit,y_low,y_high,n,y_interval\n"
    base = "private_marker,SecretGroup,001,1,0.42,s,0.37,0.49,24,CI"
    other = "private_marker,SecretGroup,002,2,0.77,s,0.59,0.83,21,CI"
    changed = "private_marker,SecretGroup,001,1,420,ms,370,490,24,CI"
    scale = {"y": {"from": "s", "to": "ms", "factor": "1000", "limits": [0, 1000]}}

    def tables(self, left, right, cols=None):
        return (self.source("private_marker.csv", (cols or self.cols) + left + "\n"),
                self.source("confidential_title.csv", (cols or self.cols) + right + "\n"))

    def test_documented_axis_settings_work_with_the_fictional_example(self):
        guide = (SKILL / "references/figure-data.md").read_text(encoding="utf-8")
        snippets = re.findall(r'\x60(\{"y":\{[^{}\n]+\}\})\x60', guide)
        self.assertEqual(len(snippets), 2)
        a, b = self.tables(self.base, self.changed)
        for opts in snippets:
            options = data_check.settings(opts.encode())
            report = data_check.compare(a, b, options)
            self.assertFalse(report["flagged"])
            self.assertEqual(report["conversion_axes"], ["y"])
            self.assertEqual(report["limits_axes"], ["y"])

    def test_utf8_bom_crlf_quoted_series_and_preserved_id(self):
        a, b = self.tables(self.base, self.base)
        a = self.source(a.name, '\ufeffpanel,series,point,x,y\r\n甲,"A,B",01,5,2.5\r\n')
        b = self.source(b.name, 'point,x,y,series,panel\n01,5,2.50,"A,B",甲\n')
        report = self.cli(data_check, a, b)
        self.assertFalse(report["flagged"])
        self.assertEqual(report["matched_rows"], 1)
        self.assertNotIn("A,B", json.dumps(report, ensure_ascii=False))

    def test_conversion_covers_centres_and_both_interval_ends(self):
        a, b = self.tables(self.base, self.changed)
        report = self.cli(data_check, a, b, "--settings", payload=self.scale)
        self.assertFalse(report["flagged"] or report["export_checked"] or report["scientific_content_verified"])
        self.assertTrue(report["visual_inspection_required"])
        self.assertEqual(report["matched_rows"], 1)
        self.assertEqual(report["conversion_axes"], ["y"])
        self.assertEqual(report["limits_axes"], ["y"])
        self.assertFalse(report["line_order_checked"])
        self.assertIn("y_unit", data_check.compare(a, b, {})["issue_counts"])

    def test_changed_centres_only_or_relabelling_alone_is_visible(self):
        for row, fields in ((self.base.replace(",s,", ",ms,"), {"y", "y_low", "y_high"}),
                            (self.changed.replace("370,490", "0.37,0.49"), {"y_low", "y_high"}),
                            (self.changed.replace(",ms,", ",s,"), {"y_unit"})):
            with self.subTest(fields=fields):
                a, b = self.tables(self.base, row)
                report = self.cli(data_check, a, b, "--settings", payload=self.scale)
                self.assertTrue(report["flagged"])
                self.assertEqual(set(report["issue_counts"]), fields)
                self.assertEqual([report["issues"][0][x] for x in ("source", "plotted")], [1, 1])

    def test_offset_only_applies_once_to_coordinates_and_endpoints(self):
        cols = "panel,series,point,x,y,x_low,x_high,x_unit,x_interval\n"
        a, b = self.tables("a,A,11,0,1.2,-1,1,C,range",
                           "a,A,11,32,12e-1,30.2,33.8,F,range", cols)
        options = {"x": {"factor": 1.8, "offset": 32, "from": "C", "to": "F"}}
        self.assertFalse(self.cli(data_check, a, b, "--settings", payload=options)["flagged"])
        b.write_text(cols + "a,A,11,32,12e-1,-1.8,1.8,F,range\n")
        self.assertEqual(self.cli(data_check, a, b, "--settings", payload=options)["issue_counts"],
                         {"x_low": 1, "x_high": 1})

    def test_decimal_precision_is_not_silently_rounded(self):
        a, b = self.tables(self.base, self.base.replace("0.42", "0.42000000000000000000000000000000001"))
        self.assertEqual(data_check.compare(a, b, {})["issue_counts"], {"y": 1})
        a, b = self.tables(self.base, self.base.replace("0.42", "4.20e-1"))
        self.assertFalse(data_check.compare(a, b, {})["flagged"])

    def test_changed_estimate_type_and_sample_count_are_separate(self):
        a, b = self.tables(self.base, self.base.replace("24,CI", "48,SD"))
        self.assertEqual(data_check.compare(a, b, {})["issue_counts"], {"n": 1, "y_interval": 1})

    def test_missing_and_added_rows_cannot_cancel_even_when_counts_match(self):
        a, b = self.tables(self.base + "\n" + self.other,
                           self.other + "\n" + self.base.replace("001", "1"))
        report = self.cli(data_check, a, b, "--lines")
        self.assertEqual(report["source_rows"], report["plotted_rows"])
        self.assertEqual(report["matched_rows"], 1)
        self.assertEqual(report["issues"], [
            {"source": 1, "plotted": None, "reasons": ["missing_point"]},
            {"source": None, "plotted": 2, "reasons": ["extra_point"]}])

    def test_series_and_panel_are_part_of_point_identity(self):
        for change in ("private_marker", "SecretGroup"):
            a, b = self.tables(self.base, self.base.replace(change, "A"))
            self.assertEqual(data_check.compare(a, b, {})["issue_counts"], {"missing_point": 1, "extra_point": 1})

    def test_line_order_uses_each_series_not_global_sort(self):
        third = self.base.replace("SecretGroup", "Alternate")
        a, b = self.tables("\n".join((self.base, self.other, third)), "\n".join((third, self.base, self.other)))
        self.assertFalse(data_check.compare(a, b, {}, lines=True)["flagged"])
        b.write_text(self.cols + "\n".join((self.other, third, self.base)) + "\n")
        self.assertFalse(data_check.compare(a, b, {})["flagged"])
        r = self.cli(data_check, a, b, "--lines")
        self.assertTrue(r["line_order_checked"])
        self.assertEqual(r["issue_counts"], {"line_order": 2})

    def test_full_loss_of_uncertainty_fields_is_flagged_at_table_level(self):
        a, b = self.tables(self.base, self.base)
        b.write_text("point,series,panel,y,x,y_unit,n\n001,SecretGroup,private_marker,.42,1,s,24\n")
        for left, right, key in ((a, b, "source_only_fields"), (b, a, "plotted_only_fields")):
            report = data_check.compare(left, right, {})
            self.assertTrue(report["flagged"])
            self.assertEqual(report[key], ["y_high", "y_interval", "y_low"])
            self.assertFalse(report["issues"])

    def test_clipping_after_conversion_is_distinct_from_clipping_now(self):
        old = self.base.replace("0.49", "1.02")
        spec = data_check.settings(json.dumps(self.scale).encode())
        # A lone upper endpoint left in seconds is also below the converted lower endpoint.
        for high, issues in (("1.02", {"y_high": 1, "converted_y_high_outside_limits": 1,
                                      "plotted_y_reversed_interval": 1}),
                             ("1020", {"y_high_outside_limits": 1})):
            a, b = self.tables(old, self.changed.replace("490", high))
            self.assertEqual(data_check.compare(a, b, spec)["issue_counts"], issues)
        a, b = self.tables(old, self.changed.replace("490", "1020"))
        expanded = data_check.settings(b'{"y":{"from":"s","to":"ms","factor":1000,"limits":[0,1100]}}')
        self.assertFalse(data_check.compare(a, b, expanded)["flagged"])

    def test_projected_risk_requires_the_declared_source_unit(self):
        spec = data_check.settings(b'{"y":{"from":"s","to":"ms","factor":1000,"log":true}}')
        for unit, expected in (("s", {"converted_y_low_nonpositive_log": 1, "y_low": 1}),
                               ("ns", {"y_unit": 1, "y_low": 1})):
            old = self.base.replace("0.37", "-0.02").replace(",s,", "," + unit + ",")
            a, b = self.tables(old, self.changed)
            self.assertEqual(data_check.compare(a, b, spec)["issue_counts"], expected)

    def test_logarithmic_display_checks_endpoints_and_final_units(self):
        a, b = self.tables(self.base.replace("0.37", "-0.01"), self.changed.replace("370", "-10"))
        spec = {"y": dict(self.scale["y"], log=True, limits=[1, 450])}
        report = self.cli(data_check, a, b, "--settings", payload=spec)
        self.assertEqual(report["issue_counts"],
                         {"y_low_nonpositive_log": 1, "y_low_outside_limits": 1, "y_high_outside_limits": 1})
        self.assertEqual(report["log_axes"], ["y"])

    def test_reversed_bounds_are_distinct_from_off_centre_intervals(self):
        for ends, flagged in (("0.50,0.60", False), ("0.60,0.50", True)):
            row = self.base.replace("0.37,0.49", ends)
            a, b = self.tables(row, row)
            report = data_check.compare(a, b, {})
            self.assertEqual(report["flagged"], flagged)
            if flagged:
                self.assertEqual(report["issue_counts"],
                                 {"source_y_reversed_interval": 1, "plotted_y_reversed_interval": 1})

    def test_rejects_gaps_nonfinite_cells_ambiguous_keys_and_broken_csv(self):
        a, b = self.tables(self.base, self.base)
        for change in ("", self.base + "\n" + self.base, self.base.replace(",001", ","),
                       self.base.replace("0.42", "Infinity"), self.base.replace("0.42", "NaN"),
                       self.base.replace("0.42", "1e12345"), self.base.replace("24", "0"),
                       self.base.replace("24", "12.5"), self.base.replace("0.42", " 0.42"),
                       self.base + ",SecretGroup", self.base.replace("CI", '"CI')):
            b.write_text(self.cols + change + "\n")
            with self.subTest(change=change), self.assertRaises((ValueError, data_check.csv.Error)):
                data_check.compare(a, b, {})
        self.cli(data_check, a, b, error=True)

    def test_rejects_incomplete_schemas_and_conversion_without_units(self):
        for header in ("panel,series,point,x,y,y_low", "panel,series,point,x,y,x_interval",
                       "panel,series,point,x,y,Series", "panel,series,point,x,y,y", "p,s,point,x,y,x_unit"):
            a, b = self.tables("a,b,1,1,1,2", "a,b,1,1,1,2", header + "\n")
            with self.subTest(header=header), self.assertRaises(ValueError):
                data_check.compare(a, b, {})
        a, b = self.tables("a,b,1,1,1", "a,b,1,1,1000", "panel,series,point,x,y\n")
        self.cli(data_check, a, b, "--settings", payload=self.scale, error=True)

    def test_bad_settings_never_echo_secrets_or_relax_the_check(self):
        a, b = self.tables(self.base, self.changed)
        for payload in ('{"x":{},"x":{"log":true}}', '{"x":{"limits":[0,NaN]}}', "[]",
                        '{"y":{"log":true,"limits":[0,100]}}', '{"x":{"limits":[2,1]}}',
                        '{"y":{"factor":"1"}}', '{"x":{"log":"true"}}', '{"y":{"round":true}}',
                        '{"y":{"from":"s","to":"ms","factor":0}}', '{"x":{"limits":[0,1,2]}}',
                        '{"x":{"from":"s","to":"ms","factor":"private_marker"}}',
                        '{"x":{"from":"s","to":"s","factor":1}}', '{"x":{"limits":[true,1]}}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                data_check.settings(payload.encode())
        self.cli(data_check, a, b, "--settings", payload={"private_marker": 0}, error=True)
        self.cli(data_check, a, b, "--settings", payload="{" * 9000, error=True)

    def test_rejects_self_comparison_and_symbolic_links(self):
        a, b = self.tables(self.base, self.base)
        self.cli(data_check, a, a, error=True)
        link = self.folder / "link.csv"
        link.symlink_to(b)
        self.cli(data_check, a, link, error=True)
        self.cli(data_check, a, self.folder / "private_marker", error=True)


class Geometry(Example):
    def test_density_depends_on_placed_size(self):
        for mm, expected, low in ((25.4, 600, False), (50.8, 300, False), (101.6, 150, True)):
            result = self.cli(checker, "--pixels", 600, 300, "--width-mm", mm, "--min-ppi", 300)
            self.assertEqual(result["ppi"]["value"], expected)
            self.assertEqual(result["ppi"]["below_minimum"], low)
            self.assertAlmostEqual(result["height_mm"], mm / 2)
            self.assertTrue(result["visual_inspection_required"])
            self.assertFalse(result["scientific_content_verified"])

    def test_no_default_requirement(self):
        result = self.cli(checker, "--pixels", 1024, 600, "--width-mm", 130)
        self.assertNotIn("minimum", result["ppi"])
        self.assertEqual(result["text_check"], "unavailable")

    def test_invalid_dimensions_and_scope(self):
        for args in ([], ["--pixels", 10, 10], ["--pixels", 0, 10, "--width-mm", 40],
                     ["--pixels", 10, 10, "--width-mm", "nan"], ["--pixels", 10, 10, "--width-mm", "-1"],
                     ["--pixels", 10, 10, "--width-mm", 50, "--min-ppi", "inf"],
                     ["--pixels", 10, 10, "--width-mm", 50, "--min-pt", 6],
                     ["--pixels", 10, 10, "--width-mm", 50, "--page", 1],
                     ["--pixels", 10, 10, "--width-mm", 50, "name.pdf"],
                     ["--pixels", 10, 10, "--width-mm", 50, "--region", 0, 0, 1, 1]):
            self.cli(checker, *args, error=True)

    def test_scaled_text_and_rotated_image_density(self):
        img = {"width": 600, "height": 300, "transform": [0, 144, -72, 0, 0, 0]}
        result = checker.pdf_metrics(288, 144, ["Example"], [6, 8], [img],
                                     width_mm=50.8, min_pt=5, min_ppi=600, labels=[])
        self.assertEqual(result["smallest_extracted_pt"], {"value": 3, "below_minimum": True, "minimum": 5})
        self.assertEqual(result["height_mm"], 25.4)
        for key in ("x_ppi", "y_ppi"):
            self.assertEqual(result["embedded_images"][0][key]["value"], 600)

    def test_skew_and_incomplete_evidence(self):
        for transform in ([72, 0, 12, 72, 0, 0], [0, 0, 0, 72, 0, 0]):
            img = {"width": 800, "height": 800, "transform": transform}
            result = checker.pdf_metrics(144, 144, [], [], [img], width_mm=None, min_pt=7, min_ppi=300, labels=["x"])
            self.assertIsNone(result["smallest_extracted_pt"])
            self.assertIsNone(result["labels"][0]["matching_lines"])
            self.assertTrue(result["embedded_images"][0]["ppi_unavailable"])
            self.assertEqual(result["width_basis"], "native_page")

    def test_label_normalization_and_boundaries(self):
        items = checker.labels_from(io.BytesIO(json.dumps(["Fig.   2", "Fig. 2b", "Fig. 12", "Delay (s)", "ms"]).encode()))
        lines = ["Fig. 22", "Fig. 2b", "Fig. 2b", "Fig. 12", "Delay (s)", "Rms", "mS"]
        self.assertEqual([r["matching_lines"] for r in checker.label_hits(lines, items)], [0, 2, 1, 1, 0])
        for labels in ([], [" "], [3], ["x", "x"], ["x   y", "x y"], ["bad\nlabel"], ["A"*500]):
            with self.assertRaises(ValueError):
                checker.labels_from(io.BytesIO(json.dumps(labels).encode()))

    def test_compact_chinese_panel_references_and_retired_labels(self):
        request = {"expected": ["图2b", "Fig. 2"], "retired": ["图2a", "图1b"]}
        items = checker.labels_from(io.BytesIO(json.dumps(request).encode()))
        result = checker.label_hits(["如图2b可见", "图2bc", "参见图2a。", "Fig. 2b", "Fig. 22"], items)
        self.assertEqual([r["matching_lines"] for r in result], [1, 0, 1, 0])
        self.assertEqual([r["finding"] for r in result], ["expected_wording_found", "expected_wording_not_found",
                                                        "old_wording_found", "no_extracted_match"])
        self.assertTrue(all(r["finding"] == "no_text" for r in checker.label_hits([], items)))
        for raw in ('{"retired":["X"],"expected":["X"]}', '{"expected":["a"],"expected":["b"]}',
                    '{"expected":"abc"}', '{"bad":[]}', '{"retired":[]}'):
            with self.assertRaises(ValueError):
                checker.labels_from(io.BytesIO(raw.encode()))

    def test_region_bounds(self):
        self.assertEqual(checker.validate_region([0, 0.4, 1, 1])[1], 0.4)
        for region in ([0, 0, 0, 1], [0, .8, 1, .1], [0, 1, 2], [-1, 0, 1, 1], [0, 0, 1.1, 1], [0, 0, 1, float("nan")]):
            with self.assertRaises(ValueError):
                checker.validate_region(region)

    def test_whole_line_keeps_nested_legend_terms_and_caption_mentions_separate(self):
        for longer, shorter in (("No filter", "filter"), ("未加载", "加载"),
                                ("not active", "active"), ("not treated", "treated")):
            items = checker.parse_labels({"expected": [shorter], "retired": [longer]})
            found = checker.label_hits([longer], items, whole=True)
            self.assertEqual([r["matching_lines"] for r in found], [0, 1])
            self.assertEqual(found[0]["inside_longer_lines"], 1)
            self.assertEqual(found[0]["finding"], "fragment_only_check_visually")
            both = checker.label_hits([longer, shorter], items, whole=True)
            self.assertEqual([r["matching_lines"] for r in both], [1, 1])
            self.assertEqual(both[0]["finding"], "expected_wording_found")
            self.assertEqual(checker.label_hits([longer], items)[0]["matching_lines"], 1)
        retired, = checker.label_hits(["Old axis was Rate"], [("retired", "Rate")], whole=True)
        self.assertEqual(retired["finding"], "fragment_only_check_visually")
        unknown, = checker.label_hits([], [("expected", "Rate")], whole=True)
        self.assertIsNone(unknown["matching_lines"])
        self.assertEqual(unknown["finding"], "no_text")

    def test_only_full_crossing_labels_need_a_second_look_in_whole_line_mode(self):
        queries = [("expected", "0"), ("expected", "Offer"), ("retired", "Cost")]
        rows = checker.label_hits(["0"], queries, whole=True, crossing=["3.0", "Offer", "Cost"])
        self.assertEqual([q["excluded_matching_lines"] for q in rows], [0, 1, 1])
        self.assertEqual([q["matching_lines"] for q in rows], [1, 0, 0])
        self.assertEqual([q["finding"] for q in rows],
                         ["expected_wording_found", "check_region_boundary", "check_region_boundary"])
        phrase, = checker.label_hits([], [queries[1]], crossing=["Offer (s)"])
        self.assertIsNone(phrase["matching_lines"])
        self.assertEqual(phrase["finding"], "check_region_boundary")

    def test_panel_checklist_rejects_invalid_or_silent_extra_fields(self):
        job = {"region": [0, 0, .5, 1], "expected": ["private_marker"]}
        for payload in ([], {}, [None], [job] * 65, [job, job], [{"region": job["region"]}],
                        [dict(job, page=1)], [dict(job, region=[False, 0, 1, 1])],
                        [dict(job, region=[0, 0, float("nan"), 1])], [dict(job, region=[0, 0, 1])],
                        [dict(job, region=[1, 0, 0, 1])], [dict(job, expected=[])],
                        [dict(job, region="0 0 1 1")], [dict(job, retired=["private_marker"])],
                        [dict(job, labels=["x"])], [dict(job, expected=["private_marker", "private_marker"])]):
            with self.assertRaises(ValueError):
                checker.panels_from(io.BytesIO(json.dumps(payload).encode()))
        with self.assertRaises(ValueError):
            checker.panels_from(io.BytesIO(b'[{"region":[0,0,1,1],"expected":["x"],"expected":["y"]}]'))
        with self.assertRaises(ValueError):
            checker.panels_from(io.BytesIO(b" " * 65537))

    def test_panel_options_do_not_allow_fallback_to_raster_or_mixed_modes(self):
        for flags in (["--panels"], ["--whole-line"], ["--panels", "--labels"]):
            self.cli(checker, "--pixels", 128, 64, "--width-mm", 25, *flags, error=True)

    def test_invalid_file_redacts_input(self):
        bad = self.source("private_marker.pdf", "confidential_title")
        self.cli(checker, bad, "--labels", payload=["SecretGroup"], error=True)
        self.cli(checker, bad, "--labels", payload='["private_marker"', error=True)


@unittest.skipUnless(importlib.util.find_spec("pymupdf"), "Optional PyMuPDF")
class PdfExports(Example):
    def setUp(self):
        super().setUp()
        import pymupdf
        self.path = self.folder / "private_marker.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=288, height=144)
            page.insert_text((12, 22), "Delay (ms)", fontsize=5.5)
            page.insert_text((156, 22), "Delay (s)", fontsize=8)
            page.insert_text((129, 78), "SecretGroup", fontsize=9)
            page = doc.new_page(width=288, height=144)
            page.draw_rect((20, 20, 60, 60))
            page = doc.new_page(width=288, height=144)
            page.insert_text((12, 22), "SecretGroup", fontsize=8)
            page.set_rotation(90)
            doc.save(self.path, no_new_id=True)

    def test_expected_text_appears_elsewhere_on_page(self):
        out = self.cli(checker, self.path, "--page", 1, "--panels", payload=[
            dict(region=[0, 0, .5, 1], expected=["Delay (s)", "Delay (ms)"]),
            dict(region=[.5, 0, 1, 1], expected=["Delay (s)"])])
        left, right = out["panels"]
        self.assertEqual(left["check_requested_placement"], [1])
        self.assertEqual(left["labels"][0]["other_region_matches"], 1)
        self.assertEqual(left["labels"][0]["matching_lines"], 0)
        self.assertEqual(right["check_requested_placement"], [])
        self.assertNotIn("Delay", json.dumps(out))
        self.assertFalse(out["scientific_content_verified"])

    def test_crossing_is_not_elsewhere(self):
        out = self.cli(checker, self.path, "--page", 1, "--region", 0, 0, .5, 1,
                       "--labels", payload={"expected":["SecretGroup"]})
        self.assertEqual(out["check_requested_placement"], [])
        self.assertEqual(out["labels"][0]["excluded_matching_lines"], 1)
        self.assertNotIn("other_region_matches", out["labels"][0])

    def test_elsewhere_on_rotated_sheet(self):
        out = self.cli(checker, self.path,"--page",3,"--region",0,.5,1,1,"--labels",
                       payload={"expected":["SecretGroup"]})
        self.assertEqual(out["check_requested_placement"], [1])
        self.assertIsNone(out["labels"][0]["matching_lines"])
        self.assertNotIn("SecretGroup",json.dumps(out))

    def test_other_pages_are_not_searched(self):
        out = self.cli(checker,self.path,"--page",2,"--region",0,0,.5,1,"--labels",
                       payload={"expected":["SecretGroup"]})
        self.assertFalse(out["check_requested_placement"])
        self.assertEqual(out["labels"][0]["finding"], "no_text")

    def test_valid_legend_outside_is_not_retired_here(self):
        out = self.cli(checker,self.path,"--page",1,"--region",.5,0,1,1,"--labels",
                       payload={"retired":["Delay (ms)"]})
        self.assertFalse(out["check_requested_placement"])
        self.assertEqual(out["labels"][0]["finding"],"no_extracted_match")

    def test_embedded_image_scales_with_sheet_and_crossing_is_excluded(self):
        import pymupdf
        path = self.folder / "placed.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=144, height=72)
            xref = doc.get_new_xref()
            doc.update_object(xref, "<<>>")
            # 24 by 12 pixels covering 72 by 36 points on a two-inch sheet.
            stream = (b"q\n72 0 0 36 12 12 cm\nBI /W 24 /H 12 /BPC 8 /CS /DeviceGray ID\n"
                      + bytes([144]) * 288 + b"\nEI\nQ\n")
            doc.update_stream(xref, stream)
            page.set_contents(xref)
            doc.save(path, no_new_id=True)
        for mm, density in ((50.8, 24), (25.4, 48)):
            result = self.cli(checker, path, "--width-mm", mm, "--min-ppi", 48)
            self.assertEqual(len(result["embedded_images"]), 1)
            image = result["embedded_images"][0]
            self.assertEqual(image["pixels"], [24, 12])
            for axis in ("x_ppi", "y_ppi"):
                self.assertEqual(image[axis]["value"], density)
                self.assertEqual(image[axis]["below_minimum"], density < 48)
        panel = self.cli(checker, path, "--region", 0, 0, .5, 1)
        self.assertEqual(panel["embedded_images"], [])
        self.assertEqual(panel["crossing_boundary_excluded"]["images"], 1)

    def test_page_selection_and_placement(self):
        self.cli(checker, self.path, error=True)
        for n in (0, 4):
            self.cli(checker, self.path, "--page", n, error=True)
        result = self.cli(checker, self.path, "--page", 1, "--width-mm", 50.8, "--labels",
                          payload=["Delay (s)", "Delay (ms)", "SecretGroup"])
        self.assertEqual([x["matching_lines"] for x in result["labels"]], [1, 1, 1])
        self.assertEqual(result["smallest_extracted_pt"]["value"], 2.75)

    def test_region_separates_live_labels_and_excludes_boundary(self):
        for region, matches, low in (([0, 0, .5, 1], [0, 1, 0], True), ([.5, 0, 1, 1], [1, 0, 0], False)):
            result = self.cli(checker, self.path, "--page", 1, "--region", *region, "--labels", "--min-pt", 7,
                              payload=["Delay (s)", "Delay (ms)", "SecretGroup"])
            self.assertEqual([x["matching_lines"] for x in result["labels"]], matches)
            self.assertEqual(result["crossing_boundary_excluded"]["text_lines"], 1)
            self.assertEqual(result["smallest_extracted_pt"]["below_minimum"], low)

    def test_stale_panel_and_other_panel_with_expected_unit(self):
        labels = {"expected": ["Delay (s)"], "retired": ["Delay (ms)"]}
        stale = self.cli(checker, self.path, "--page", 1, "--region", 0, 0, .5, 1, "--labels", payload=labels)
        self.assertEqual([r["finding"] for r in stale["labels"]], ["expected_wording_not_found", "old_wording_found"])
        page = self.cli(checker, self.path, "--page", 1, "--labels", payload=labels)
        self.assertEqual([r["matching_lines"] for r in page["labels"]], [1, 1])

    def test_outline_only_page_leaves_label_question_open(self):
        result = self.cli(checker, self.path, "--page", 2, "--labels", payload=["SecretGroup"])
        self.assertEqual(result["text_check"], "unavailable")
        self.assertIsNone(result["labels"][0]["matching_lines"])
        self.assertIsNone(result["smallest_extracted_pt"])

    def test_rotated_region_uses_displayed_page_orientation(self):
        result = self.cli(checker, self.path, "--page", 3, "--region", .5, 0, 1, .5, "--labels",
                          payload=["SecretGroup"])
        self.assertEqual(result["labels"][0]["matching_lines"], 1)
        self.assertAlmostEqual(result["width_mm"], 50.8)

    def test_multiple_regions_do_not_pool_counts_or_hide_crossing_text(self):
        job = {"expected": ["Delay (s)"], "retired": ["Delay (ms)"]}
        requests = [dict(job, region=[.5, 0, 1, .35]), dict(job, region=[0, 0, .5, .35]),
                    dict(job, region=[0, .35, .5, 1])]
        data = self.cli(checker, self.path, "--page", 1, "--panels", "--min-pt", 7, payload=requests)
        a, b, c = data["panels"]
        self.assertEqual([p["panel"] for p in data["panels"]], [1, 2, 3])
        self.assertEqual([x["matching_lines"] for x in a["labels"]], [1, 0])
        self.assertEqual(a["review_reasons"], [])
        self.assertEqual([x["matching_lines"] for x in b["labels"]], [0, 1])
        self.assertEqual(set(b["review_reasons"]), {"small_type", "old_wording_found", "expected_wording_not_found"})
        self.assertEqual(c["text_check"], "unavailable")
        self.assertIn("crossing_boundary", c["review_reasons"])
        self.assertIn("no_extractable_text", c["review_reasons"])
        self.assertEqual(data["flagged_panels"], [2, 3])
        self.assertTrue(data["visual_inspection_required"])
        self.assertFalse(data["scientific_content_verified"])
        self.assertTrue(all(p["label_mode"] == "whole_line" for p in data["panels"]))
        self.assertTrue(all(p["width_mm"] == 101.6 for p in data["panels"]))

    def test_crossing_label_is_not_called_missing_or_present_in_wrong_panel(self):
        jobs = [{"region": [0, 0, .5, 1], "expected": ["SecretGroup"]},
                {"region": [0, .34, 1, .85], "expected": ["SecretGroup"]}]
        data = self.cli(checker, self.path, "--page", 1, "--panels", payload=jobs)
        left, center = data["panels"]
        self.assertEqual(left["labels"][0]["matching_lines"], 0)
        self.assertEqual(left["labels"][0]["excluded_matching_lines"], 1)
        self.assertEqual(left["labels"][0]["finding"], "check_region_boundary")
        self.assertNotIn("expected_wording_not_found", left["review_reasons"])
        self.assertIn("check_region_boundary", left["review_reasons"])
        self.assertEqual(center["labels"][0]["matching_lines"], 1)
        self.assertEqual(center["labels"][0]["excluded_matching_lines"], 0)
        self.assertEqual(center["labels"][0]["finding"], "expected_wording_found")

    def test_transparent_pdf_labels_never_count_as_visible_or_set_font_size(self):
        import pymupdf
        path = self.folder / "confidential_title.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=240, height=120)
            page.insert_text((15, 30), "SecretGroup", fontsize=4, render_mode=3)
            page.insert_text((15, 60), "private_marker", fontsize=5, fill_opacity=0)
            page.insert_text((150, 30), "SecretGroup", fontsize=10)
            page.insert_text((150, 60), "Stroke", fontsize=9, render_mode=1)
            doc.save(path, no_new_id=True)
        jobs = [{"region": [0, 0, .5, 1], "expected": ["SecretGroup"], "retired": ["private_marker"]},
                {"region": [.5, 0, 1, 1], "expected": ["SecretGroup", "Stroke"]}]
        data = self.cli(checker, path, "--panels", "--min-pt", 7, payload=jobs)
        left, right = data["panels"]
        if left["unknown_opacity_lines"]:
            self.assertIn("opacity_metadata_unavailable", left["review_reasons"])
            return
        self.assertEqual(data["flagged_panels"], [1])
        self.assertEqual(left["transparent_lines_excluded"], 2)
        self.assertFalse(left["smallest_extracted_pt"])
        for label in left["labels"]:
            self.assertEqual(label["transparent_matching_lines"], 1)
            self.assertIsNone(label["matching_lines"])
            self.assertEqual(label["finding"], "check_text_visibility")
        self.assertEqual([x["matching_lines"] for x in right["labels"]], [1, 1])
        report = self.cli(checker, path, "--labels", "--min-pt", 7, payload=["SecretGroup"])
        self.assertEqual(report["labels"][0]["matching_lines"], 1)
        self.assertEqual(report["labels"][0]["transparent_matching_lines"], 1)
        self.assertIn("check_text_visibility", report["review_reasons"])
        self.assertFalse(report["smallest_extracted_pt"]["below_minimum"])

    def test_partial_invisibility_and_unknown_opacity_are_per_panel_warnings(self):
        import pymupdf
        with pymupdf.open() as doc:
            page = doc.new_page(width=200, height=50)
            data = {"blocks": [{"lines": [
                {"bbox": (5, 5, 85, 20), "spans": [{"text": "No ", "size": 7, "alpha": 0},
                                                   {"text": "filter", "size": 8, "alpha": 255}]},
                {"bbox": (110, 5, 180, 20), "spans": [{"text": "Check", "size": 9}]}]}]}
            query = dict(labels=checker.parse_labels({"expected": ["filter", "No filter", "Check"]}),
                         width_mm=None, min_pt=None, min_ppi=None, whole=True)
            a, b = [checker.inspect_region(page, data, [], region, **query)
                    for region in ([0, 0, .5, 1], [.5, 0, 1, 1])]
        self.assertEqual(a["transparent_lines_excluded"], 1)
        self.assertIsNone(a["labels"][0]["matching_lines"])
        self.assertEqual(a["labels"][1]["finding"], "check_text_visibility")
        self.assertEqual(a["unknown_opacity_lines"], 0)
        self.assertEqual(b["transparent_lines_excluded"], 0)
        self.assertEqual(b["unknown_opacity_lines"], 1)
        self.assertIn("opacity_metadata_unavailable", b["review_reasons"])

    def test_negated_legend_in_pdf_does_not_establish_positive_label(self):
        import pymupdf
        path = self.folder / "contrast.pdf"
        with pymupdf.open() as doc:
            page = doc.new_page(width=144, height=72)
            page.insert_text((8, 18), "No SecretGroup", fontsize=9)
            page.insert_text((8, 54), "SecretGroup", fontsize=9)
            doc.save(path, no_new_id=True)
        query = {"expected": ["SecretGroup"], "retired": ["No SecretGroup"]}
        top = self.cli(checker, path, "--region", 0, 0, 1, .5, "--labels", "--whole-line", payload=query)
        self.assertEqual([r["matching_lines"] for r in top["labels"]], [0, 1])
        self.assertIn("fragment_only_check_visually", top["review_reasons"])
        self.assertEqual(top["label_mode"], "whole_line")
        batch = self.cli(checker, path, "--panels", payload=[dict(query, region=[0, 0, 1, .5]),
                                                           dict(query, region=[0, .5, 1, 1])])
        self.assertEqual(batch["flagged_panels"], [1])
        self.assertEqual([r["matching_lines"] for r in batch["panels"][1]["labels"]], [1, 0])
        self.assertEqual(batch["panels"][0]["labels"], top["labels"])

    def test_whole_panel_can_miss_a_swap_between_two_legend_entries(self):
        import pymupdf
        path = self.folder / "swapped.pdf"
        with pymupdf.open() as doc:
            for labels in (("Reference", "Test"), ("Test", "Reference")):
                page = doc.new_page(width=240, height=90)
                page.draw_rect((15, 33, 19, 37))
                page.draw_circle((135, 35), 2)
                page.insert_text((28, 38), labels[0], fontsize=9)
                page.insert_text((146, 38), labels[1], fontsize=9)
            doc.save(path, no_new_id=True)
        # The mapping comes from the example source. Text extraction cannot infer it.
        jobs = [dict(region=[0, 0, 1, 1], expected=["Reference", "Test"]),
                dict(region=[0, .2, .5, .6], expected=["Reference"], retired=["Test"]),
                dict(region=[.5, .2, 1, .6], expected=["Test"], retired=["Reference"])]
        for page, flagged in ((1, []), (2, [2, 3])):
            result = self.cli(checker, path, "--page", page, "--panels", payload=jobs)
            self.assertEqual(result["flagged_panels"], flagged)
            broad, left, right = result["panels"]
            self.assertEqual([x["matching_lines"] for x in broad["labels"]], [1, 1])
            for spot in (left, right):
                self.assertEqual([x["matching_lines"] for x in spot["labels"]], [1, 0] if page == 1 else [0, 1])
            self.assertTrue(result["visual_inspection_required"])
            self.assertFalse(result["scientific_content_verified"])

    def test_panel_list_preserves_placement_scale_and_rotated_coordinate_system(self):
        plan = [dict(region=[.5, 0, 1, .5], expected=["SecretGroup"]),
                dict(region=[0, 0, .5, .5], expected=["SecretGroup"])]
        results = self.cli(checker, self.path, "--page", 3, "--width-mm", 25.4, "--panels",
                           "--min-pt", 5, payload=plan)
        a, b = results["panels"]
        self.assertEqual(a["labels"][0]["matching_lines"], 1)
        self.assertEqual(a["smallest_extracted_pt"]["value"], 4)
        self.assertIn("small_type", a["review_reasons"])
        self.assertIsNone(b["labels"][0]["matching_lines"])
        self.assertTrue(all(p["page_scale"] == .5 for p in (a, b)))

    def test_rejects_conflicting_regions_missing_page_and_bad_final_query(self):
        job = dict(region=[0, 0, .5, 1], expected=["private_marker"])
        self.cli(checker, self.path, "--panels", payload=[job], error=True)
        self.cli(checker, self.path, "--page", 1, "--panels", "--region", 0, 0, .5, 1, payload=[job], error=True)
        self.cli(checker, self.path, "--page", 1, "--panels", payload=[job, {"private_marker": 1}], error=True)
        self.cli(checker, self.path, "--page", 1, "--whole-line", payload=job, error=True)


@unittest.skipUnless(importlib.util.find_spec("PIL"), "Optional Pillow")
class RasterExports(Example):
    def test_single_image_headers_and_ignored_density_tag(self):
        from PIL import Image
        for ext in ("png", "jpg", "tiff"):
            path = self.folder / ("private_marker." + ext)
            Image.new("RGB", (256, 128), "white").save(path, dpi=(600, 600))
            result = self.cli(checker, path, "--width-mm", 25.4)
            self.assertEqual(result["ppi"]["value"], 256)
            self.assertEqual(result["pixels"], [256, 128])

    def test_multiframe_and_nonstandard_orientation(self):
        from PIL import Image
        img = Image.new("RGB", (36, 72), "white")
        tiff = self.folder / "multi.tiff"
        img.save(tiff, save_all=True, append_images=[img])
        self.cli(checker, tiff, "--width-mm", 30, error=True)
        jpeg = self.folder / "rotate.jpg"
        exif = img.getexif()
        exif[274] = 6
        img.save(jpeg, exif=exif)
        self.cli(checker, jpeg, "--width-mm", 30, error=True)


class FigureCues(Example):
    def setUp(self):
        super().setUp()
        self.rules = lookup.read_guidance(SKILL / "references/patterns.md")

    def test_bilingual_cues_and_relevant_alternatives(self):
        for rule, *comments in (
            ("R01", "Please clarify the sample size in the figure legend.", "请明确图 4B 的样本量。", "请明确 Fig. 4B 的样本量。"),
            ("R13", "The panel has wrong units.", "图2b的单位写反了。", "The y axis should be in nm instead of µm.",
             "Fig. 3b shows the wrong units."),
            ("R58", "The red and green curves merge in greyscale.", "色盲读者难以区分红绿曲线。",
             "Improve the resolution of Fig. 1.", "The curves look similar in black-and-white.",
             "Can the labels on Fig. 2 be larger?", "Fig. 1 in grayscale is hard to interpret.",
             "Please improve Fig. 3.", "请重绘图2b。", "Please improve the contrast between the plotted curves.",
             "The legend conceals the top of each error bar.", "The black-and-white image is poorly cropped.",
             "The legends overlap the data points.", "Panel b is cropped.", "彩图分辨率太低。", "单栏排版后坐标轴标签太小。"),
            ("R71", "What do the error bars represent?", "请分别说明图2b和2c中的误差线表示什么。",
             "Do the black and gray lines represent controls?", "请问图中黑线表示什么意思？",
             "Show individual data points.", "请叠加原始数据点。"),
            ("R93", "I cannot see the error bars.", "误差棒被点遮挡。"),
            ("R72", "Update all cross-references after moving the panel.", "把分图移入补充材料，并同步修改文中图号。")):
            for comment in comments:
                with self.subTest(comment=comment):
                    self.assertIn(rule, [r["rule"] for r in lookup.suggest(self.rules, comment)][:3])

    def test_unrelated_resolution_color_and_disclaimers(self):
        for query in ("A timely resolution of this matter.", "我们研究的是色盲人群。", "We are not asking about legend overlap.",
                      "The staff panel is too small.", "Our conclusion considers gene panel resolution.",
                      "The line of work concerns colorblind patients.",
                      "I am not asking about Fig. 2 and its overlapping labels.",
                      "不需要讨论图中标签太小。", "The manuscript includes a high-resolution chronology."):
            self.assertNotIn("R58", [x["rule"] for x in lookup.suggest(self.rules, query)])

    def test_combined_requests_retain_unmatched_portions(self):
        parts = lookup.suggest_parts(self.rules, "The legends overlap.\nprivate_marker! 请说明误差棒表示什么。")
        self.assertEqual(len(parts), 3)
        self.assertEqual(parts[1]["matches"], [])
        self.assertIn("R58", {r["rule"] for r in parts[0]["matches"]})
        self.assertIn("R71", {r["rule"] for r in parts[-1]["matches"]})
        self.assertNotIn("private_marker", json.dumps(parts))

    def test_inset_scope_reference_uncertainty_and_units(self):
        for code, queries in (
            ("R71", ["Explain the inset in Fig. D4.c.", "The inset in Fig. E3 was not described.",
                     "What do the blue arrows denote?", "请说明图内小图。", "放大图未解释。", "两个蓝色点代表什么？"]),
            ("R93", ["Please plot an uncertainty band.", "The plot is lacking visible error bars.",
                     "请补充误差带。", "未显示每组误差线。"]),
            ("R13", ["The caption lists days while the axis shows hours.", "图注是厘米，纵轴写毫米。"])):
            for query in queries:
                with self.subTest(query=query):
                    self.assertIn(code, [h["rule"] for h in lookup.suggest(self.rules, query)][:3])
        for query in ("I am not asking about Fig. D4.c and the unexplained inset.",
                      "Please clarify the text on line 23.", "无需讨论图内小图的含义。"):
            self.assertNotIn("R71", [h["rule"] for h in lookup.suggest(self.rules, query)])


if __name__ == "__main__":
    unittest.main()
