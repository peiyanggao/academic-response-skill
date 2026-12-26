"""Independent item lists, grading and case lookup on fictional inputs. / 用虚构材料核查清单、评级与案例筛选。"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SKILL = "academic-response"
ARCHIVE = None


def load(name):
    spec = importlib.util.spec_from_file_location(name, dest / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def setUpModule():
    global dest, grade, lookup
    dest = ROOT / SKILL
    if ARCHIVE:
        from build_skill import unpack_verified
        temp = tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(temp.cleanup)
        dest = unpack_verified(ARCHIVE, Path(temp.name) / "verified")
        print("Running verified ZIP / 正在运行已核对的解压包", flush=True)
    grade, lookup = load("response_score"), load("case_lookup")


def run(tool, folder, *args, bad=False):
    task = subprocess.run([sys.executable, "-I", "-B", str(dest / "scripts" / (tool + ".py")), *args],
                          text=True, capture_output=True, cwd=folder, timeout=15)
    if bad:
        if task.returncode != 2 or task.stdout or "Traceback" in task.stderr:
            raise AssertionError(task)
        return task.stderr
    if task.returncode:
        raise AssertionError(task.stderr)
    return json.loads(task.stdout) if task.stdout else None


def originals():
    return {"schema": "requests-2", "rechecked": True, "sources": {
        "letter": {"state": "complete", "location": "Response v2, R1.2"},
        "evidence": {"state": "complete", "location": "Table 2, p. 9"},
        "revision": {"state": "complete", "location": "Methods p. 8"},
        "reviews": {"state": "complete", "location": "Reviewer 1, point 2"},
        "editor": {"state": "complete", "location": "Decision, E1", "applies_to": "Article, round 1",
                   "checked_on": "2024-12-15"},
        "policy": {"state": "not_applicable", "location": "", "applies_to": "", "checked_on": ""}},
        "items": [{"id": uid, "kind": kind, "round": "1", "speaker": speaker, "number": number, "part": part,
                   "location": location, "request": text, "strength": strength, "alternative": ""}
                  for uid, kind, speaker, number, part, location, text, strength in [
            ("R1.2a", "reviewer", "R1", "2", "a", "R1.2", "Give the denominator", "request"),
            ("R1.2b", "reviewer", "R1", "2", "b", "R1.2", "Explain missing labels", "request"),
            ("E1a", "editor", "Editor", "E1", "a", "E1 sentence 1", "Keep numbering", "required"),
            ("E1b", "editor", "Editor", "E1", "b", "E1 sentence 2", "Quote the new text", "required"),
            ("表 2", "evidence", "Authors", "2", "a", "Table 2", "Verify accuracy", "check"),
            ("Methods", "trace", "Authors", "2", "a", "Methods", "Locate the revision", "check")]]}


def sheet_for(module, manifest):
    sheet = module.prepare(manifest)
    for entry, (value, observation) in zip(sheet["checks"], [
            ("96 eligible", "Denominator stated"), ("Four excluded", "Reason given for missing labels"),
            ("R1.2", "Number kept"), ("Methods quotation", "Matches paragraph 1"),
            ("90/96", "Table 2 confirms 90/96"), ("Methods 181–185", "p. 8 contains the cited text")]):
        entry.update(status="addressed", reply="R1.2", reported=value, basis=observation, action="Retain this detail.")
    for key, item in sheet["axes"].items():
        item.update(status="rated", score=3 if key == "reasoning" else 4, basis="Reviewed R1.2", action="Retain detail")
    return sheet


class Assessment(unittest.TestCase):
    def setUp(self):
        self.items = originals()
        self.sheet = sheet_for(grade, self.items)

    def rebind(self):
        self.sheet["original_items"] = grade.inventory(self.items)

    def test_original_fields_are_independent_of_row_order(self):
        self.items["items"].reverse()
        self.sheet["checks"].reverse()
        self.items = json.loads(json.dumps(self.items, sort_keys=True, indent=4))
        self.assertEqual(self.evaluate()["total"], 95)
        self.items["items"][0]["request"] = "Locate a different revision"
        with self.assertRaisesRegex(ValueError, "Original list changed"):
            self.evaluate()

    def test_every_original_item_field_and_every_item_kind(self):
        changes = {"id": "R1.2c", "kind": "reader", "round": "2", "speaker": "R2", "number": "3", "part": "c",
                   "location": "R1.3", "request": "Show the denominator", "strength": "suggestion",
                   "alternative": "An appendix table is allowed."}
        self.assertEqual(set(changes), set(grade.template()["items"][0]))
        self.assertEqual(len(changes["request"]), len(self.items["items"][0]["request"]))
        for field, value in changes.items():
            updated = deepcopy(self.items)
            updated["items"][0][field] = value
            for only in (False, True):
                with self.subTest(field=field, coverage=only), self.assertRaisesRegex(ValueError, "Original list changed"):
                    grade.assess(updated, self.sheet, coverage_only=only)
        for i, point in enumerate(self.items["items"]):
            altered = deepcopy(self.sheet)
            altered["original_items"]["items"][point["id"]]["request"] = "Private changed question"
            with self.subTest(item=i), self.assertRaisesRegex(ValueError, "request") as err:
                grade.report(self.items, altered)
            self.assertNotIn("Private changed question", str(err.exception))
        self.items["items"][0]["request"] = "报告分母"
        self.sheet = sheet_for(grade, self.items)
        for text in ("报告分子", "报告 分母", "报告分母。", "报告分母\n"):
            self.items["items"][0]["request"] = text
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "request"):
                grade.radar(self.items, self.sheet)

    def test_every_source_field_including_locations_dates_and_status(self):
        self.items["sources"]["policy"].update(state="complete", location="https://example.org/rules",
                                                applies_to="Article", checked_on="2024-12-15")
        self.items["items"][3].update(kind="policy", location="Section 1", speaker="Journal")
        self.sheet = sheet_for(grade, self.items)
        self.assertEqual(self.evaluate()["total"], 95)
        count = 0
        for source, row in self.items["sources"].items():
            for field in row:
                updated = deepcopy(self.items)
                updated["sources"][source][field] = {"state": "excerpt", "location": "https://example.org/other",
                    "applies_to": "Review", "checked_on": "2024-12-14"}[field]
                for only in (False, True):
                    with self.subTest(source=source, field=field, coverage=only), self.assertRaisesRegex(
                            ValueError, "sources." + source + "." + field):
                        grade.assess(updated, self.sheet, coverage_only=only)
                count += 1
        self.assertEqual(count, 16)

    def test_snapshot_types_scope_and_membership(self):
        for key, value in (("schema", "older"), ("rechecked", False), ("rechecked", 1)):
            altered = deepcopy(self.sheet)
            altered["original_items"][key] = value
            with self.assertRaisesRegex(ValueError, "Original list changed"):
                grade.assess(self.items, altered)
        for action in ("add", "delete", "extra", "remove"):
            updated = deepcopy(self.items)
            if action == "add":
                updated["items"].append(dict(updated["items"][0], id="new", part="other"))
            if action == "delete":
                updated["items"].pop()
            if action == "extra":
                updated["items"][0]["extra"] = "extra"
            if action == "remove":
                del updated["items"][0]["alternative"]
            with self.subTest(action=action), self.assertRaises(ValueError):
                grade.assess(updated, self.sheet)

    def test_cli_refuses_changed_text_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / "sheet.json").write_text(json.dumps(self.sheet), encoding="utf-8")
            self.items["items"][0]["request"] = "Show the denominator"
            (folder / "requests.json").write_text(json.dumps(self.items), encoding="utf-8")
            msg = run("response_score", folder, "sheet.json", "--requests", "requests.json",
                      "--report", "report.md", "--svg", "review.svg", bad=True)
            self.assertIn("items[1].request", msg)
            self.assertNotIn("Show the denominator", msg)
            self.assertFalse((folder / "report.md").exists() or (folder / "review.svg").exists())

    def evaluate(self, **kwargs):
        return grade.assess(self.items, self.sheet, **kwargs)

    def test_control_and_rounding(self):
        self.assertEqual(sum(w for _, w, *_ in grade.AXES), 100)
        result = self.evaluate()
        self.assertEqual(result["total"], 95)
        self.assertEqual(result["priority"], [])
        self.assertEqual(result["coverage"]["requests"], dict(expected=4, checked=4, resolved=4))
        self.assertEqual(result["coverage"]["verification"], dict(expected=2, checked=2, resolved=2))
        self.sheet["axes"]["language"]["score"] = 3
        self.assertEqual(self.evaluate()["total"], 93)
        self.assertIn("93/100", grade.report(self.items, self.sheet, "en"))
        self.assertIn("93 / 100", grade.radar(self.items, self.sheet))

    def test_delete_each_check_without_changing_grades(self):
        reference = deepcopy(self.sheet["checks"])
        for c in reference:
            with self.subTest(item=c["id"]):
                self.sheet["checks"] = [r for r in reference if r != c]
                result = self.evaluate()
                self.assertIsNone(result["total"])
                self.assertEqual(result["unassessed"], [c["id"]])
                self.assertEqual(result["priority"], [c["id"]])
                self.assertEqual(result["omitted"], [])
                self.assertNotIn("95 / 100", grade.radar(self.items, self.sheet))
                report = grade.report(self.items, self.sheet)
                self.assertIn(c["id"], report.split("## 原意见与回信对照")[0])
                self.assertNotIn("确认漏答", report)
                self.assertIn("未核查", report)

    def test_original_identity_and_rounds(self):
        self.items["items"][2]["strength"] = "suggestion"
        with self.assertRaisesRegex(ValueError, "Original list changed"):
            self.evaluate()
        self.items = originals()
        self.sheet["checks"][2]["required"] = False
        with self.assertRaises(ValueError):
            self.evaluate()
        del self.sheet["checks"][2]["required"]
        row = deepcopy(self.items["items"][0])
        self.items["items"].append(row)
        for ident in ("Ｒ１.２Ａ", "another-id"):
            row["id"] = ident
            with self.assertRaises(ValueError):
                self.rebind()
        row["round"] = "2"
        self.rebind()
        self.assertEqual(self.evaluate()["unassessed"], ["another-id"])

    def test_duplicate_unknown_and_legacy_check(self):
        for uid in ("R1.2a", "E5", "r1.2A"):
            self.sheet["checks"][2]["id"] = uid
            with self.assertRaises(ValueError):
                self.evaluate()
        with self.assertRaises(ValueError):
            grade.assess(self.items, {"rubric": "pilot-1", "checks": []})
        with self.assertRaises(ValueError):
            json.loads('{"score":4,"score":0}', object_pairs_hook=grade.unique_object)

    def test_binding_omission_stops_high_score(self):
        self.sheet["checks"][3].update(status="omitted", reply="", reported="", basis="No quotation", action="Quote Methods")
        self.sheet["axes"]["journal"]["score"] = 3
        result = self.evaluate()
        self.assertEqual(result["rated"], 7)
        self.assertIsNone(result["total"])
        self.assertEqual(result["unmet_required"], ["E1b"])
        self.assertEqual(result["omitted"], ["E1b"])
        self.assertEqual(result["unassessed"], [])
        self.assertIn("仍有必改项", grade.radar(self.items, self.sheet))
        self.assertNotIn("93/100", grade.report(self.items, self.sheet))
        self.sheet["axes"]["journal"]["score"] = 4
        self.assertIsNone(self.evaluate()["scores"]["journal"])

    def test_conflict_stops_high_score_and_precedes_omissions(self):
        self.sheet["checks"][4].update(status="conflict", reported="90/100", basis="Table 2 reports 90/96",
                                       action="Reconcile denominators")
        self.sheet["axes"]["evidence"]["score"] = 1
        result = self.evaluate()
        self.assertIsNone(result["total"])
        self.assertEqual(result["conflicts"], ["表 2"])
        self.assertEqual(result["rated"], 7)
        self.assertIn("先核对冲突事实", grade.radar(self.items, self.sheet))
        self.sheet["checks"][1]["status"] = "omitted"
        self.sheet["checks"][3]["status"] = "partial"
        self.assertEqual(self.evaluate()["priority"][:3], ["表 2", "E1b", "R1.2b"])
        body = grade.report(self.items, self.sheet)
        self.assertLess(body.index("表 2"), body.index("E1b"))
        self.assertLess(body.index("E1b"), body.index("R1.2b"))

    def test_direct_request_and_suggestion(self):
        self.sheet["checks"][0]["status"] = "partial"
        self.sheet["axes"]["reviewer"]["score"] = 3
        self.assertIsNone(self.evaluate()["total"])
        self.items["items"][0]["strength"] = "suggestion"
        self.rebind()
        self.assertIsNotNone(self.evaluate()["total"])
        self.sheet["checks"][0]["status"] = "justified"
        self.sheet["axes"]["reviewer"]["score"] = 4
        self.assertEqual(self.evaluate()["total"], 95)
        self.sheet["checks"][2]["status"] = "justified"
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_alternative_waiver_and_reader(self):
        self.sheet["checks"][2]["status"] = "alternative"
        with self.assertRaises(ValueError):
            self.evaluate()
        self.items["items"][2]["alternative"] = "E1 allows a cross-reference table"
        self.items["items"][0].update(kind="reader", speaker="Reader")
        self.rebind()
        self.assertEqual(self.evaluate()["total"], 95)
        self.sheet["checks"][2].update(status="waived", reply="Editor addendum, paragraph 3")
        self.assertEqual(self.evaluate()["total"], 95)
        self.items["sources"]["editor"]["state"] = "quoted"
        self.rebind()
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_unknown_and_unchecked_do_not_count_as_zero(self):
        self.sheet["checks"][0]["status"] = "unknown"
        self.sheet["axes"]["reviewer"]["score"] = 0
        result = self.evaluate()
        self.assertIsNone(result["total"])
        self.assertIsNone(result["scores"]["reviewer"])
        self.assertEqual(result["unknown"], ["R1.2a"])
        self.assertEqual(result["omitted"], [])
        self.assertEqual(result["coverage"]["requests"], dict(expected=4, checked=4, resolved=3))
        self.sheet = grade.prepare(self.items)
        coverage = self.evaluate(coverage_only=True)
        self.assertEqual(len(coverage["unassessed"]), 6)
        self.assertEqual(coverage["coverage"]["requests"]["checked"], 0)
        self.assertEqual(coverage["scores"], {})
        body = grade.report(self.items, self.sheet, coverage_only=True)
        self.assertNotIn("得分", body)
        self.assertNotIn("/100", body)

    def test_source_placeholders(self):
        for value in ("", "  ", "未提供", "N/A", " n. a. ", "Ｎ／Ａ", "Not provided", "未核对", "不适用", "–", "TBD", "unknown"):
            self.items["sources"]["editor"]["location"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "editor.location"):
                self.rebind()
        self.items = originals()
        for k in ("letter", "evidence", "revision"):
            saved = self.items["sources"][k]["location"]
            self.items["sources"][k]["location"] = "未提供"
            with self.assertRaisesRegex(ValueError, k + ".location"):
                self.evaluate()
            self.items["sources"][k]["location"] = saved
        self.sheet["checks"][4]["basis"] = "未核实"
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_no_uninspected_evidence(self):
        self.items["sources"]["evidence"].update(state="missing", location="")
        self.rebind()
        with self.assertRaises(ValueError):
            self.evaluate()
        self.sheet["checks"][4].update(status="unknown", basis="Table pending", action="Obtain table 2")
        self.assertIsNone(self.evaluate()["total"])
        self.assertIsNone(self.evaluate()["scores"]["evidence"])
        self.items["sources"]["editor"].update(state="missing", location="", checked_on="", applies_to="")
        with self.assertRaises(ValueError):
            self.rebind()

    def test_absent_rules_are_distinct_from_not_applicable(self):
        self.items["sources"]["policy"]["state"] = "missing"
        self.rebind()
        self.assertIsNone(self.evaluate()["total"])
        self.assertEqual(self.evaluate()["missing_sources"], ["policy"])
        self.assertIn("尚缺核查材料。 公开刊规", grade.report(self.items, self.sheet))
        self.items["sources"]["policy"]["state"] = "not_applicable"
        self.rebind()
        self.assertEqual(self.evaluate()["total"], 95)
        self.sheet["checks"][4]["status"] = "partial"
        self.sheet["axes"]["evidence"]["score"] = 3
        self.assertIsNone(self.evaluate()["total"])

    def test_policy_separate_scope_and_date(self):
        policy = self.items["sources"]["policy"]
        policy.update(state="complete", location="https://journal.example/rules", applies_to="Article",
                      checked_on="2024-12-15")
        self.rebind()
        self.assertIsNone(self.evaluate()["total"])
        self.assertEqual(self.evaluate()["uncovered_sources"], ["policy"])
        self.items["items"][3].update(kind="policy", location="Section 3", speaker="Journal")
        self.rebind()
        self.assertEqual(self.evaluate()["total"], 95)
        for key, value in (("applies_to", "N/A"), ("location", "https://"), ("location", "Journal name"),
                           ("checked_on", "2026-02-30")):
            with self.subTest(key=key, value=value):
                old = policy[key]
                policy[key] = value
                with self.assertRaises(ValueError):
                    self.rebind()
                policy[key] = old

    def test_dates_are_bounded_by_today_and_the_historical_review(self):
        today = date.today()
        yesterday = (today - timedelta(days=1)).isoformat()
        tomorrow = (today + timedelta(days=1)).isoformat()
        self.items["sources"]["policy"].update(state="complete", location="https://example.org/rules",
                                                applies_to="Article", checked_on=yesterday)
        self.items["sources"]["editor"]["checked_on"] = yesterday
        for key in ("editor", "policy"):
            row = self.items["sources"][key]
            for value in (tomorrow, "2099-12-31", "2024-02-30", "20240503"):
                row["checked_on"] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.rebind()
            row["checked_on"] = today.isoformat()
            self.rebind()
            self.items["as_of"] = yesterday
            with self.assertRaisesRegex(ValueError, "after review date"):
                self.rebind()
            row["checked_on"] = yesterday
            self.rebind()
            self.assertIn(yesterday, grade.report(self.items, self.sheet))
            self.items["as_of"] = today.isoformat()
            with self.assertRaisesRegex(ValueError, "as_of"):
                self.evaluate()
            del self.items["as_of"]
        for day in (tomorrow, "", True):
            self.items["as_of"] = day
            with self.assertRaisesRegex(ValueError, "as_of"):
                self.rebind()

    def test_reasoning_requires_a_substantive_answer(self):
        for row in self.sheet["checks"][:2]:
            row.update(status="omitted", reply="", reported="", basis="Absent in full letter", action="Respond")
        for score in (4, 2, 0):
            self.sheet["axes"]["reasoning"]["score"] = score
            result = self.evaluate()
            self.assertIsNone(result["scores"]["reasoning"])
            self.assertIn("reasoning", result["suppressed_axes"])
            self.assertIsNone(result["total"])
        self.sheet["checks"][0].update(status="addressed", reply="Point 1", reported="96 eligible")
        self.assertEqual(self.evaluate()["scores"]["reasoning"], 0)
        self.sheet["axes"]["reasoning"]["score"] = 4
        self.assertIsNone(self.evaluate()["scores"]["reasoning"])

    def test_reasoning_for_an_editor_does_not_create_reviewer_items(self):
        self.items["sources"]["reviews"].update(state="not_applicable", location="")
        for row in self.items["items"][:2]:
            row.update(kind="editor", speaker="Editor", number="E2", location="Decision E2", substantive=True)
        self.sheet["axes"]["reviewer"].update(status="not_applicable", score=None, basis="Editor only")
        self.rebind()
        result = self.evaluate()
        self.assertEqual(result["scores"]["reasoning"], 3)
        self.assertEqual(result["reasoning_items"], ["R1.2a", "R1.2b"])
        self.assertEqual(result["scores"]["journal"], 4)
        self.assertEqual(result["not_applicable"], ["reviewer"])
        self.assertEqual(result["coverage"]["requests"]["expected"], 4)
        self.assertIsNone(result["total"])
        self.assertIn("· Reasoning", grade.report(self.items, self.sheet, "en"))
        self.items["items"][0]["substantive"] = False
        with self.assertRaisesRegex(ValueError, "substantive"):
            self.evaluate()
        self.items["items"][1]["substantive"] = False
        self.rebind()
        with self.assertRaisesRegex(ValueError, "reasoning"):
            self.evaluate()
        for index, flag, bad in ((0, "substantive", 1), (0, "request_complete", "true"),
                                 (4, "substantive", True), (5, "request_complete", True)):
            altered = deepcopy(self.items)
            altered["items"][index][flag] = bad
            with self.assertRaises(ValueError):
                grade.inventory(altered)

    def test_omission_needs_full_request_and_full_letter(self):
        self.sheet["checks"][0].update(status="omitted", reply="", reported="",
                                       basis="Entire response lacks counts", action="Give counts")
        for source in ("excerpt", "quoted", "complete"):
            for letter in ("complete", "excerpt"):
                for flag in (True, False, None):
                    self.items["sources"]["reviews"]["state"] = source
                    self.items["sources"]["letter"]["state"] = letter
                    row = self.items["items"][0]
                    row.pop("request_complete", None)
                    if flag is not None:
                        row["request_complete"] = flag
                    self.rebind()
                    with self.subTest(source=source, letter=letter, complete=flag):
                        if letter == "complete" and (flag if flag is not None else source == "complete"):
                            self.assertEqual(self.evaluate()["omitted"], ["R1.2a"])
                            self.assertIsNone(self.evaluate()["total"])
                        else:
                            with self.assertRaisesRegex(ValueError, "excerpts"):
                                self.evaluate()
        self.items["sources"]["letter"]["state"] = "complete"
        self.items["items"][0]["request_complete"] = False
        self.sheet = sheet_for(grade, self.items)
        self.assertIsNone(self.evaluate()["total"])
        self.assertIsNone(self.evaluate()["scores"]["reasoning"])
        self.assertIsNone(self.evaluate()["scores"]["reviewer"])
        self.assertIn("limited_scope", self.evaluate()["limitations"])

    def test_short_negative_answer_is_not_a_missing_locator_or_basis(self):
        row = self.sheet["checks"][1]
        row.update(basis="Table 2 confirms zero exclusions", reply="Point 2", action="Retain")
        for value in ("无", "无。", "None", "none.", "0"):
            row["reported"] = value
            self.assertEqual(self.evaluate()["total"], 95)
        for field, value in (("reported", "N/A"), ("reported", "未核实"), ("reported", ""),
                             ("reply", "无"), ("basis", "None"), ("action", "无")):
            altered = deepcopy(self.sheet)
            altered["checks"][1].update(reported="无")
            altered["checks"][1][field] = value
            with self.assertRaises(ValueError):
                grade.assess(self.items, altered)

    def test_scope_only_partial_excerpts_and_no_recheck(self):
        self.items["rechecked"] = False
        self.rebind()
        self.assertIsNone(self.evaluate()["total"])
        self.items["rechecked"] = True
        self.items["sources"]["reviews"]["state"] = "quoted"
        self.rebind()
        self.assertIsNone(self.evaluate()["total"])
        self.assertEqual(self.evaluate()["scores"]["reviewer"], 4)
        self.items["sources"]["letter"]["state"] = "excerpt"
        self.rebind()
        self.sheet["checks"][1]["status"] = "omitted"
        with self.assertRaisesRegex(ValueError, "excerpts"):
            self.evaluate()
        self.sheet["checks"][1]["status"] = "unknown"
        self.assertIn("仅评所给片段", grade.report(self.items, self.sheet))

    def test_partial_evidence_can_support_a_fact_but_never_a_full_score(self):
        for key in ("evidence", "revision"):
            with self.subTest(source=key):
                m = originals()
                m["sources"][key]["state"] = "excerpt"
                sheet = sheet_for(grade, m)
                self.assertEqual(grade.assess(m, sheet)["scores"]["evidence"], 4)
                self.assertIsNone(grade.assess(m, sheet)["total"])
                self.assertIn("limited_scope", grade.assess(m, sheet, coverage_only=True)["limitations"])
                self.assertIn("材料覆盖有限", grade.report(m, sheet))
                self.assertIn("No overall score", grade.radar(m, sheet, "en"))
                m["sources"][key]["state"] = "complete"
                with self.assertRaisesRegex(ValueError, "Original list changed"):
                    grade.assess(m, sheet)
                self.assertEqual(grade.assess(m, sheet_for(grade, m))["total"], 95)

    def test_letter_only_and_na(self):
        self.items["items"] = []
        self.items["sources"] = grade.sources_template(grade.SOURCE_NAMES)
        self.items["sources"]["letter"].update(state="complete", location="Draft v1")
        self.sheet = grade.prepare(self.items)
        for k, row in self.sheet["axes"].items():
            row.update(basis="Visible text only", action="Check sources")
            if k in ("language", "tone"):
                row.update(status="rated", score=4)
            if k == "trace":
                row.update(status="not_applicable", basis="No revision claimed")
        result = self.evaluate()
        self.assertEqual(result["rated"], 2)
        self.assertEqual(result["not_applicable"], ["trace"])
        self.assertEqual(len(result["missing"]), 4)
        self.assertIsNone(result["total"])
        self.assertIn("不适用", grade.report(self.items, self.sheet))
        drawing = grade.radar(self.items, self.sheet)
        self.assertEqual((drawing.count("<polygon"), drawing.count("<circle")), (4, 2))
        self.assertIn("材料不足", drawing)
        self.sheet["axes"]["evidence"].update(status="rated", score=4)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_invalid_grades_and_inapplicable_claim(self):
        for val in (True, 4.0, -1, 5, None, "4"):
            self.sheet["axes"]["language"]["score"] = val
            with self.assertRaises(ValueError):
                self.evaluate()
        self.sheet["axes"]["language"]["score"] = 4
        self.sheet["axes"]["journal"].update(status="not_applicable", score=None)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_private_excerpts_do_not_escape_report_or_enter_plot(self):
        self.sheet["checks"][0]["reported"] = "Private123 | <img src=x> ![x](http://example.org)\\n**test**"
        for lang in ("zh", "en"):
            image = grade.radar(self.items, self.sheet, lang)
            ElementTree.fromstring(image)
            self.assertNotIn("Private123", image)
            self.assertNotIn("example.org", image)
            report = grade.report(self.items, self.sheet, lang)
            self.assertIn("Private123", report)
            self.assertNotIn("<img", report)
            self.assertNotIn("![x]", report)

    def test_cli_in_private_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            def cli(*args, bad=False):
                return run("response_score", folder, *args, bad=bad)
            self.assertEqual(cli("--template"), grade.template())
            cli("--template", "--out", "start.json")
            cli("--template", "--out", "start.json", bad=True)
            (folder / "requests.json").write_text(json.dumps(self.items), encoding="utf-8")
            cli("--prepare", "requests.json", "--out", "sheet.json")
            self.assertEqual(grade.read(folder / "sheet.json"), grade.prepare(self.items))
            (folder / "sheet.json").write_text(json.dumps(self.sheet), encoding="utf-8")
            args = ("sheet.json", "--requests", "requests.json")
            self.assertIsNone(cli(*args, "--coverage-only", "--report", "check.md")["total"])
            cli(*args, "--coverage-only", "--svg", "score.svg", bad=True)
            self.assertEqual(cli(*args, "--lang", "en", "--report", "result.md", "--svg", "score.svg"), self.evaluate())
            self.assertEqual((folder / "result.md").read_text(encoding="utf-8"), grade.report(self.items, self.sheet, "en"))
            self.assertEqual((folder / "score.svg").read_text(encoding="utf-8"), grade.radar(self.items, self.sheet, "en"))
            if os.name == "posix":
                for name in ("start.json", "sheet.json", "result.md", "score.svg"):
                    self.assertEqual((folder / name).stat().st_mode & 0o077, 0)
            cli(*args, "--svg", "score.svg", "--report", "no.md", bad=True)
            self.assertFalse((folder / "no.md").exists())
            cli("sheet.json", bad=True)
            (folder / "sheet.json").write_text('{"checks":[], "checks":[]}', encoding="utf-8")
            cli(*args, bad=True)


class Progress(unittest.TestCase):
    """Fictional regression fixtures. They carry no historic grades."""
    def make(self, step="finalized", yes=("revised",), no=(), state="unknown", proof="revision"):
        m = originals()
        m["items"].append(dict(m["items"][-1], id="P", kind="progress", part="b",
                               request="Check appendix B in v2", claimed_step=step, confirmed_steps=list(yes),
                               ruled_out_steps=list(no), proof_source=proof, location="Appendix B sign-off log"))
        s = sheet_for(grade, m)
        if state != "unassessed":
            s["checks"][-1].update(status=state, reply="Letter paragraph 3", reported=step,
                                   basis="Appendix B, release log for v2", action="Use supported wording.")
        return m, s

    def test_fact_can_hold_without_finalization(self):
        m, s = self.make()
        r = grade.assess(m, s)
        self.assertEqual(r["verification_by_kind"]["evidence"], {"表 2": "addressed"})
        self.assertEqual(r["verification_by_kind"]["progress"], {"P": "unknown"})
        self.assertEqual(r["scores"]["evidence"], 4)
        self.assertIsNone(r["scores"]["trace"])
        self.assertIsNone(r["total"])
        self.assertIn("声称 已定稿 · 确认 已修改", grade.report(m, s))
        self.assertIn("Claimed finalized", grade.report(m, s, "en"))

    def test_progress_can_hold_with_conflicting_fact(self):
        m, s = self.make(yes=("finalized",), state="addressed")
        s["checks"][4].update(status="conflict", reported="90/100")
        r = grade.assess(m, s)
        self.assertEqual(r["conflicts"], ["表 2"])
        self.assertEqual(r["scores"]["trace"], 4)
        self.assertIsNone(r["scores"]["evidence"])
        self.assertIsNone(r["total"])

    def test_bilingual_progress_report_through_last_section(self):
        for progress in ("addressed", "conflict", "unknown", "unassessed"):
            m, s = self.make(yes=("finalized",) if progress == "addressed" else ("revised",),
                             no=("finalized",) if progress == "conflict" else (), state=progress)
            for coverage in (True, False):
                text = grade.report(m, s, "en", coverage)
                for phrase in ("Factual support", "Revision location", "Progress wording",
                               "Original items and replies", "Claimed finalized", "## Scope",
                               "Verify extraction and source accuracy separately."):
                    self.assertIn(phrase, text)
                for cn in ("核对项", "材料范围", "进度措辞", "声称 已定稿", "暂不合成总分", "原意见与回信对照"):
                    self.assertNotIn(cn, text)
                self.assertIn("表 2", text)  # never silently translate the source ID
                self.assertIn("## 材料范围", grade.report(m, s, "zh", coverage))

    def test_neighbors_do_not_imply_completion_or_denial(self):
        for step, previous in [("finalized", "revised"), ("approved", "sent_for_approval"),
                               ("submitted", "included"), ("public", "deposited"), ("verified", "completed"),
                               ("completed", "planned"), ("included", "submitted")]:
            with self.subTest(step=step):
                m, s = self.make(step, [previous])
                self.assertEqual(grade.assess(m, s)["unknown"], ["P"])
                for wrong in ("addressed", "conflict", "justified", "partial", "omitted"):
                    s["checks"][-1]["status"] = wrong
                    with self.assertRaisesRegex(ValueError, "unknown"):
                        grade.assess(m, s, True)
                changed = self.make(step, [previous, step], state="addressed")
                self.assertEqual(grade.assess(*changed)["total"], 95)
                denied = self.make(step, [previous], [step], state="conflict")
                self.assertEqual(grade.assess(*denied)["conflicts"], ["P"])
                self.assertIsNone(grade.assess(*denied)["total"])

    def test_missing_progress_and_evidence(self):
        m, s = self.make(state="unassessed")
        s["checks"].pop()
        self.assertEqual(grade.assess(m, s)["unassessed"], ["P"])
        m["sources"]["revision"].update(state="missing", location="")
        with self.assertRaisesRegex(ValueError, "direct support"):
            grade.prepare(m)
        m["items"][-1]["confirmed_steps"] = []
        grade.prepare(m)

    def test_all_step_fields_part_of_private_copy(self):
        for name, value in [("claimed_step", "submitted"), ("confirmed_steps", ["approved"]),
                            ("ruled_out_steps", ["public"]), ("proof_source", "editor")]:
            with self.subTest(field=name):
                m, s = self.make()
                m["items"][-1][name] = value
                for limited in (True, False):
                    with self.assertRaisesRegex(ValueError, name):
                        grade.assess(m, s, limited)

    def test_invalid_steps_or_untrusted_source(self):
        for key, value in [("confirmed_steps", ["revised", "revised"]), ("proof_source", "letter"),
                           ("ruled_out_steps", ["revised"]), ("claimed_step", "done"),
                           ("confirmed_steps", "submitted"), ("ruled_out_steps", [False])]:
            m, _ = self.make()
            m["items"][-1][key] = value
            with self.assertRaises(ValueError):
                grade.prepare(m)


class ProgressIntegration(unittest.TestCase):
    def test_approval_alone_cannot_prove_the_revision_is_locatable(self):
        m, _ = Progress().make("approved", ("approved",), state="addressed", proof="editor")
        del m["items"][-2]
        s = sheet_for(grade, m)
        s["checks"][-1].update(status="addressed", reply="Letter item three", reported="Approved",
                                basis="Decision, paragraph five", action="Keep approval wording")
        r = grade.assess(m, s)
        self.assertIsNone(r["scores"]["trace"])
        self.assertEqual(r["scores"]["evidence"], 4)
        self.assertIsNone(r["total"])
        self.assertIn("no_revision_check", r["limitations"])
        self.assertIn("只登记了进度", grade.report(m, s, coverage_only=True))
        self.assertIn("Traceability is unscored", grade.report(m, s, "en"))
        self.assertIn("未单列", grade.report(m, s))

    def test_missing_progress_cannot_silently_look_checked(self):
        m = originals()
        s = sheet_for(grade, m)
        self.assertIn("未单列进度断言", grade.report(m, s))
        self.assertIn("No progress claims", grade.report(m, s, "en"))
        self.assertEqual(grade.assess(m, s)["verification_by_kind"]["progress"], {})

    def test_separate_claims_with_mixed_steps_and_fact(self):
        m, _ = Progress().make()
        m["items"].append(dict(m["items"][-1], id="p2", part="c", claimed_step="revised"))
        s = sheet_for(grade, m)
        for check, state, claim in zip(s["checks"][-2:], ["unknown", "addressed"], ["finalized", "revised"]):
            check.update(status=state, reply="App B", reported=claim, basis="v2 records revision",
                         action="Describe only documented actions")
        s["checks"][4].update(status="conflict", reported="90/100")
        r = grade.assess(m, s)
        self.assertEqual(r["priority"], ["表 2", "P"])
        body = grade.report(m, s)
        for line in ("事实依据**　有直接支持 0/1", "修订位置**　有直接支持 1/1", "进度措辞**　有直接支持 1/2"):
            self.assertIn(line, body)
        self.assertNotIn("App B", grade.radar(m, s))

    def test_duplicate_keys_preserve_privacy(self):
        with self.assertRaisesRegex(ValueError, "Duplicate key") as problem:
            json.loads('{"confidential-id":1,"confidential-id":2}', object_pairs_hook=grade.unique_object)
        self.assertNotIn("confidential-id", str(problem.exception))


class FieldAliases(unittest.TestCase):
    def test_field_aliases_and_separate_units(self):
        self.assertEqual(lookup.disciplines("astronomy; 天文学；cell biology; neuroscience; immunology"),
                         ["天文学", "细胞生物学", "神经科学", "免疫学"])
        self.assertEqual(lookup.disciplines("Computer Science;Computational Science;Biomedical Engineering;Engineering"),
                         ["计算机科学", "计算科学", "生物医学工程", "工程"])
        self.assertEqual(lookup.disciplines("climatology; hydrology; Earth sciences; exercise science; New field"),
                         ["气候科学", "水文学", "地球科学", "运动科学", "New field"])


class AuditPlan(unittest.TestCase):
    def test_costs_action_and_budget(self):
        solver = load("audit_plan")
        sample = {"costs": {"log": 1, "all_tables": 5, "caption": 1}, "states": [
            {"id": key, "action": action, "readings": {"log": a, "all_tables": key, "caption": b}}
            for key, a, b, action in [("a", 0, 0, "check"), ("b", 1, 1, "leave"), ("c", 1, 0, "revise")]]}
        result = solver.plan(sample, 1)
        self.assertEqual(result["worst_cost"], 2)
        self.assertEqual(result["best_first"], ["caption", "log"])
        self.assertFalse(result["guaranteed_within_budget"])
        self.assertTrue(result["conditional_on_supplied_states"])
        for r in sample["states"]:
            step = result["tree"]
            while "check" in step:
                value = r["readings"][step["check"]]
                step, = [p["then"] for p in step["branches"] if p["reading"] == value]
            self.assertEqual(step["action"], r["action"])
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "input.json").write_text(json.dumps(sample), encoding="utf-8")
            output = run("audit_plan", folder, "input.json", "--budget", "2")
            self.assertTrue(output["guaranteed_within_budget"])

    def test_no_information_and_ambiguous_readings(self):
        solver = load("audit_plan")
        problem = {"costs": {}, "states": [{"id": s, "action": s, "readings": {}} for s in ("a", "b")]}
        self.assertEqual(solver.plan(problem)["status"], "indistinguishable")
        problem["states"][1]["action"] = "a"
        self.assertEqual(solver.plan(problem)["worst_cost"], 0)
        for invalid in (-1, True, 1.5, "0"):
            with self.assertRaises(ValueError):
                solver.plan(problem, invalid)
        problem["costs"]["version"] = 1
        with self.assertRaises(ValueError):
            solver.plan(problem)


class Thresholds(unittest.TestCase):
    def test_order_and_ties(self):
        tool = load("threshold_check")
        from itertools import product
        tests = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y,
                 ">": lambda x, y: x > y, ">=": lambda x, y: x >= y}
        for a, b, first, second in product((-1, 1), (-1, 1), tests, tests):
            with self.subTest(a=a, b=b, first=first, second=second):
                sample = range(-2, 3)
                data = dict(comparable=True, reported=[first, str(a)], applied=[second, str(b)],
                            counts=[[str(i), i + 3] for i in sample])
                out = tool.compare(data)
                matches = lambda i: (tests[first](i, a), tests[second](i, b))
                values = sample if a != b else [a - 1, a, a + 1]
                self.assertEqual([(r["reported_keep"], r["applied_keep"]) for r in out["regions"]],
                                 [matches(i) for i in values])
                self.assertEqual(out["same_definition"], a == b and first == second)
                for k, order in zip(("both", "reported_only", "applied_only", "neither"),
                                    ((True, True), (True, False), (False, True), (False, False))):
                    self.assertEqual(out["observed"][k], sum(i + 3 for i in sample if matches(i) == order))
                self.assertEqual(out["observed"]["total"], 15)
                self.assertEqual(out["observed"]["changed"], sum(i + 3 for i in sample if len(set(matches(i))) == 2))

    def test_boundary_precision_and_absent_counts(self):
        tool = load("threshold_check")
        data = dict(comparable=True, reported=["<", ".1"], applied=["≤", "1e-1"])
        self.assertIsNone(tool.compare(data)["observed"])
        data["counts"] = [["0.0999999999999999999999999", 2], ["0.10000000000000000000001", 2]]
        self.assertFalse(tool.compare(data)["same_definition"])
        self.assertEqual(tool.compare(data)["observed"]["changed"], 0)
        data["counts"].append(["0.100", 3])
        self.assertEqual(tool.compare(data)["observed"]["applied_only"], 3)
        data.update(applied=[">", ".1"])
        self.assertEqual(tool.compare(data)["observed"]["changed"], 4)
        data.update(reported=["≥", "0"], applied=[">=", "-0.000"])
        self.assertTrue(tool.compare(data)["same_definition"])

    def test_unsupported_or_ambiguous_inputs(self):
        tool = load("threshold_check")
        data = dict(comparable=True, reported=["<", ".1"], applied=["<=", "0.1"])
        for patch in ({"comparable": 1}, {"comparable": False}, {"units": "cm"}, {"reported": []},
                      {"reported": ["≤", None]}, {"applied": ["!=", "1"]}, {"counts": None}, {"counts": []},
                      {"reported": ["<", 0.1]}, {"counts": [["1.1", 1], ["1.10", 2]]},
                      {"counts": [["0", 3], ["-0", 2]]}, {"counts": [["1", True]]}, {"counts": [["1", -1]]},
                      {"counts": [["1", "10"]]}, {"counts": [[".1", 0]]}, {"counts": [["2", 10**12 + 1]]},
                      {"counts": [[str(i), 1] for i in range(1001)]}, {"counts": ["11"]}):
            with self.assertRaises(ValueError):
                tool.compare(dict(data, **patch))
        for bad in ("NaN", "inf", "−6", "1..2", " 1", "1e-99999", "１", "11%", "1_0", "7"*81):
            with self.assertRaises(ValueError):
                tool.compare(dict(data, applied=["<=", bad]))

    def test_threshold_stdin_is_private(self):
        payload = '{"comparable":true,"reported":["<","3.214569"],"applied":["<=","3.214569"]}'
        with tempfile.TemporaryDirectory() as tmp:
            for sample in (payload, payload.replace("true", "true,\"comparable\":true"),
                           "PrivateSentinel", "a"*100001, "["*3000, payload.replace("3.214569", "PrivateSentinel")):
                job = subprocess.run([sys.executable, "-I", "-B", str(dest/"scripts"/"threshold_check.py")],
                                     text=True, capture_output=True, cwd=tmp, input=sample, timeout=15)
                self.assertNotIn("PrivateSentinel", job.stdout + job.stderr)
                self.assertNotIn("3.214569", job.stdout + job.stderr)
                self.assertNotIn("Traceback", job.stderr)
                if sample == payload:
                    self.assertFalse(json.loads(job.stdout)["same_definition"])
                    self.assertEqual(job.returncode, 0)
                else:
                    self.assertEqual((job.returncode, job.stdout), (2, ""))
            self.assertFalse(os.listdir(tmp))


class BoundReports(unittest.TestCase):
    def setUp(self):
        self.tool = load("threshold_check")
        self.record = dict(kind="bound", reply=["at most", "6.4"], manuscript=["≥", "6.40"],
                           scope=dict(same_quantity=True, same_purpose=True, same_conditions=True,
                                      same_scale=True, same_precision=True))

    def test_the_only_shared_value_need_not_have_been_observed(self):
        result = self.tool.compare_bounds(self.record)
        self.assertEqual(result["differences"], ["direction"])
        self.assertEqual(result["common_values"], "boundary_only")
        self.assertEqual(result["review"], "hold")
        self.assertNotIn("observed", result)
        self.assertNotIn("6.4", json.dumps(result))
        for l, r in (("不超过", "at MOST"), ("小于或等于", "≤"), ("不低于", "at least"),
                     ("大于", "above"), ("<", "less than"), ("大于等于", " ≥ ")):
            result = self.tool.compare_bounds(dict(self.record, reply=[l, "-0"], manuscript=[r, "0e-4"]))
            self.assertTrue(result["same_statement"])
            self.assertEqual(result["review"], "verify_source")
            self.assertEqual(result["differences"], [])

    def test_continuous_bound_intersections(self):
        from itertools import product
        signs = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y,
                 ">": lambda x, y: x > y, ">=": lambda x, y: x >= y}
        for a, b, left, right in product((-2, 2), (-2, 2), signs, signs):
            data = dict(self.record, reply=[left, str(a)], manuscript=[right, str(b)])
            result = self.tool.compare_bounds(data)
            together = [x for x in range(-6, 7) if signs[left](x, a) and signs[right](x, b)]
            self.assertEqual(result["common_values"], "none" if not together else
                             "boundary_only" if len(together) == 1 else "range")
            same = a == b and left == right
            self.assertEqual(result["same_statement"], same)
            self.assertEqual(result["review"], "verify_source" if same else "hold")
            self.assertEqual("value" in result["differences"], a != b)
            self.assertEqual("inclusive" in result["differences"], (len(left) == 2) != (len(right) == 2))
            self.assertEqual("direction" in result["differences"], (left[0] == "<") != (right[0] == "<"))
        changed = dict(self.record, reply=["<", "1.000000000000000000000000001"], manuscript=["<", "1"])
        self.assertEqual(self.tool.compare_bounds(changed)["differences"], ["value"])

    def test_missing_alignment_blocks_the_comparison(self):
        for field in self.record["scope"]:
            for value in (False, None):
                checked = self.tool.compare_bounds(dict(self.record, scope={**self.record["scope"], field: value}))
                self.assertFalse(checked["compared"])
                self.assertEqual(checked["check_scope"], [field])
                self.assertIsNone(checked["same_statement"])
                self.assertIsNone(checked["differences"])
                self.assertIsNone(checked["common_values"])
        for patch in ({"counts": []}, {"scope": {"same": True}}, {"scope": None},
                      {"scope": dict(self.record["scope"], same_precision=1)},
                      {"scope": dict(self.record["scope"], same_units=True)}, {"kind": "included"},
                      {"reply": ["limit", "6.4"]}, {"reply": ["<", "6.4%"]},
                      {"manuscript": ["about", "6.4"]}, {"manuscript": ["greater than", 6.4]},
                      {"manuscript": ["!=", "inf"]}, {"manuscript": ["<", "0", "ms"]}):
            with self.assertRaises(ValueError):
                self.tool.compare_bounds(dict(self.record, **patch))

    def test_separate_input_modes_and_no_echo(self):
        good = json.dumps(self.record)
        with tempfile.TemporaryDirectory() as tmp:
            for sample in (good, good.replace('"kind":', '"kind":"bound","kind":'),
                           good.replace("6.4", "PrivateSentinel"), good.replace("bound", "record")):
                job = subprocess.run([sys.executable, "-I", "-B", str(dest / "scripts" / "threshold_check.py")],
                                     text=True, capture_output=True, cwd=tmp, input=sample, timeout=15)
                self.assertNotIn("6.4", job.stdout + job.stderr)
                self.assertNotIn("PrivateSentinel", job.stdout + job.stderr)
                self.assertNotIn("Traceback", job.stderr)
                if sample == good:
                    self.assertEqual(job.returncode, 0)
                    self.assertEqual(json.loads(job.stdout)["review"], "hold")
                else:
                    self.assertEqual((job.returncode, job.stdout), (2, ""))
            self.assertFalse(os.listdir(tmp))


class CaseLookup(unittest.TestCase):
    def test_all_public_examples_recover_their_own_rule(self):
        rows = lookup.read_guidance(dest / "references/patterns.md")
        self.assertEqual(len(rows), 98)
        self.assertEqual(set(lookup.CONCEPTS), {row["rule"] for row in rows})
        for groups in lookup.CONCEPTS.values():
            self.assertGreaterEqual(len(groups.split("|")), 2)
            for terms in groups.split("|"):
                self.assertRegex(terms, r"[a-z]{3,}")
                self.assertRegex(terms, r"[一-鿿]{2,}")
        for row in rows:
            for lang in ("en", "zh"):
                with self.subTest(rule=row["rule"], lang=lang):
                    question = row["cue_" + lang]
                    first = lookup.suggest(rows, "  " + question.upper() + "  ")[0]
                    self.assertEqual((first["rule"], first["match_type"]), (row["rule"], "example"))

    def test_public_examples_related_terms_and_compound_requests(self):
        rows = lookup.read_guidance(dest / "references/patterns.md")
        for question, code in (
                ("Were the uncertainty estimates calculated for the mean response or a future individual?", "R03"),
                ("你们显示的区间是在估计总体均值，还是预测一个新个体？", "R03"),
                ("The current title promises too much.", "R78")):
            results = lookup.suggest(rows, "PrivateSentinel421 " + question)
            self.assertEqual((results[0]["rule"], results[0]["match_type"]), (code, "related"))
            self.assertNotIn("PrivateSentinel421", json.dumps(results))
        for text, codes in (
                ("Please send me both sets of raw outputs and identify the model.", {"R28", "R38"}),
                ("请给出两个数据集各自的输出，并说明用的是哪种模型。", {"R28", "R38"}),
                ("Please recompute it, withdraw the claim, or identify the model in both places.", {"R17", "R28"}),
                ("请重算或删除，或者在附表和方法部分写明所用模型。", {"R17", "R28"})):
            self.assertLessEqual(codes, {hit["rule"] for hit in lookup.suggest(rows, text)[:3]})
        for text in ("Please clarify how this was done.", "这个地方还是不够明确。", "We are impressed with the presentation."):
            self.assertEqual(lookup.suggest(rows, text), [])

    def test_only_explicit_disclaimers_remove_a_topic(self):
        rows = lookup.read_guidance(dest / "references/patterns.md")
        for text, absent, present in (
                ("I am **not** asking about statistical power. Was the cutoff prespecified?", "R26", "R02"),
                ("I'm not asking for the source code but please explain the cutoff.", "R40", "R02"),
                ("我问的不是统计功效，而是分母。", "R26", "R41"),
                ("没有要求做敏感性分析，我关心的是样本量是否足够。", "R24", "R26"),
                ("We did not ask for the individual outputs. Please identify the model.", "R38", "R28")):
            answers = {r["rule"] for r in lookup.suggest(rows, text)}
            self.assertIn(present, answers)
            self.assertNotIn(absent, answers)
        for text in ("Why did you not report statistical power?", "为什么没有报告统计功效？"):
            self.assertIn("R26", {h["rule"] for h in lookup.suggest(rows, text)})
        self.assertEqual(lookup.suggest(rows, "I am not asking about statistical power."), [])

    def test_topic_combinations_remain_local_and_specific(self):
        rows = lookup.read_guidance(dest / "references/patterns.md")
        for query, target in (
                ("A new site used the network with frozen weights.", "R42"),
                ("样本来自几只不同的小鼠，每只测了多少次？", "R01"),
                ("Would testing another hospital count as validation?", "R09"),
                ("区间反映未来单个对象还是均值？", "R03"),
                ("What proportion of the samples were dropped after enrollment?", "R05")):
            with self.subTest(query=query):
                self.assertEqual(lookup.suggest(rows, query)[0]["rule"], target)
        for query in ("We saw an effect. Size of the supplemental files?",
                      "My comment is negative. Examples would help.", "请重新发送邀请信和会议日程。",
                      "Can I get an extension of two weeks?", "会议能改到下周二吗？",
                      "The reviews came back. Please forward today's email.",
                      "Does the electronic submission system accept French names?",
                      "Where do I find the invoice?", "这个期刊收多少版面费？"):
            self.assertEqual(lookup.suggest(rows, query), [], query)

    def test_case_and_format_aliases_select_identical_records(self):
        papers = json.loads((dest / "references/contexts.json").read_text(encoding="utf-8"))
        counts = {"Article": 10, "Analysis": 2, "Technical Report": 2, "Brief Communication": 2}
        for name, aliases in lookup.FORMATS.items():
            reference = lookup.select(papers, article_type=name)
            self.assertEqual(len(reference), counts.get(name, 0))
            for alias in aliases:
                with self.subTest(name=name, alias=alias):
                    self.assertEqual(lookup.select(papers, article_type=alias), reference)
                    for tag in ("医学", "engineering"):
                        self.assertEqual(lookup.select(papers, tags=[tag], article_type=alias),
                                         lookup.select(papers, tags=[tag], article_type=name))
        self.assertFalse(lookup.select(papers, article_type="来信"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "types.csv"
            path.write_text("doi,article_type,文章类型\n10.9999/a,Article,研究文章\n"
                            "10.9999/a,研究论文,\n10.9999/b,,\n10.9999/c,Unknown,\n", encoding="utf-8")
            rows = lookup.read_catalog(path)
            self.assertEqual([r["doi"] for r in lookup.select(rows, article_type="ARTICLES")], ["10.9999/a"])
            self.assertEqual(lookup.select(rows, article_type="研究论文"), lookup.select(rows, article_type="Article"))
            self.assertEqual(len(rows), 3)
            path.write_text("doi,article_type,文章类型\n10.9999/a,Analysis,研究论文\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Conflicting aliases"):
                lookup.read_catalog(path)

    def test_identical_cues_show_alternatives_under_limits(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for phrase, group in (("Training overlap", {"R12", "R79"}), ("数据泄漏", {"R09", "R79"}),
                              ("训练集重叠", {"R12", "R79"}), ("wrong reference", {"R72", "R80"})):
            full = lookup.suggest(rows, phrase)
            direct = lookup.limited_suggestions(full, 1)
            self.assertEqual(len(direct), 1)
            self.assertEqual({direct[0]["rule"], *direct[0]["same_cues"]}, group)
            self.assertEqual(lookup.suggest_parts(rows, phrase, 1)[0]["matches"], direct)
            self.assertNotIn("same_cues", full[0])
            self.assertFalse(lookup.limited_suggestions(full, 0))
        selected = lookup.guidance(rows, topic="E")
        filtered = lookup.suggest_parts(selected, "Training overlap", 1)[0]["matches"]
        self.assertEqual(filtered[0]["rule"], "R79")
        self.assertNotIn("same_cues", filtered[0])
        two = lookup.suggest_parts(rows, "Training overlap and test contamination", 2)[0]["matches"]
        self.assertTrue(all("same_cues" not in hit for hit in two))
        self.assertEqual(two[0]["rule"], "R79")

    def test_reporting_and_reopened_requests(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        examples = [
            ("R91", "Please provide exact P-values.", "星号代表什么？", "We report exact dates."),
            ("R92", "I still cannot find it.", "上轮说已修订，还是找不到。", "I found the previous rebuttal."),
            ("R93", "The error bars are missing.", "为什么看不到误差棒？", "Name the error bars."),
            ("R94", "Same number of trials?", "两组人数配平了吗？", "Participants returned for follow-up."),
        ]
        for code, en, zh, other in examples:
            for text in (en, zh):
                result = lookup.suggest_parts(rows, text, 1)
                self.assertEqual(result[0]["matches"][0]["rule"], code, text)
            self.assertNotIn(code, {x["rule"] for x in lookup.suggest(rows, other)})
        for col in (1,2):
            text = " ".join(e[col] for e in examples) + " PrivateSentinel."
            result = lookup.suggest_parts(rows, text, 1)
            self.assertEqual([x["matches"][0]["rule"] if x["matches"] else None for x in result],
                             ["R91","R92","R93","R94",None])
            self.assertNotIn("PrivateSentinel", json.dumps(result))
        self.assertFalse(lookup.guidance(rows, rule="R94", tags=["生命科学","神经科学"]))

    def test_scope_of_a_total_release_or_correction(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        examples = [
            ("R95", "These shares do not sum to 100%.", "三项比例之和不到百分之百。", "The costs add up to 100 dollars."),
            ("R96", "What is the gain over the previous version?", "比现有最优方案好多少？", "Cite the original version."),
            ("R97", "Have you tested this release?", "新版代码能运行吗？", "Correct the release date."),
            ("R98", "The claim still appears in the abstract.", "回信说已删除，为什么文中还有？", "The issue now appears resolved."),
        ]
        for code, en, zh, other in examples:
            for text in (en, zh):
                hits = lookup.suggest(rows, text)
                self.assertEqual(hits[0]["rule"], code, text)
            self.assertNotIn(code, {x["rule"] for x in lookup.suggest(rows, other)})
        for col in (1, 2):
            text = " ".join(e[col] for e in examples) + " PrivateSentinel."
            result = lookup.suggest_parts(rows, text, 1)
            self.assertEqual([x["matches"][0]["rule"] if x["matches"] else None for x in result],
                             ["R95", "R96", "R97", "R98", None])
            self.assertNotIn("PrivateSentinel", json.dumps(result))
        self.assertFalse(lookup.guidance(rows, rule="R95", tags=["社会科学", "遗传学"]))
        self.assertIn("R95", {x["rule"] for x in lookup.suggest(rows, "Why do these not add up to 100％?")})
        self.assertNotIn("R95", {x["rule"] for x in lookup.suggest(rows, "These add up to 100 people.")})

    def test_specific_comparisons_and_access(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for number, en, zh, avoid in (
            (84, "Significant in one group. Is there an interaction test?", "只有一组显著，交互检验呢？", "Social interactions were recorded."),
            (85, "Who approves each data access request?", "申请后多久可以拿到？", "What was the actual response time on the device?"),
            (86, "Absolute counts or fraction of time?", "能补绝对个数吗？", "An absolute difference in speed."),
            (87, "What is the sign convention?", "两幅图谁减谁？", "The author should sign here."),
            (88, "What happened to the original analysis?", "换了指标后旧结果呢？", "The original file is missing."),
            (89, "Can we see the effect size?", "差异有多大？", "The paper size is incorrect."),
            (90, "What was held fixed?", "固定温度后测过吗？", "One spelling issue was fixed.")):
            rule = "R%02d" % number
            for note in (en, zh):
                self.assertIn(rule, [r["rule"] for r in lookup.suggest(rows, note)], note)
            self.assertNotIn(rule, [r["rule"] for r in lookup.suggest(rows, avoid)])

    def test_compound_contrast_scope(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for text, wanted in (
            ("Interaction test? Data access request? Absolute counts? Order of subtraction?", ["R84","R85","R86","R87"]),
            ("更换分析？差异有多大？固定温度？PrivateSentinel。", ["R88","R89","R90",None]),
            ("效应量？只有一组显著？负刻度？", ["R89","R84","R87"])):
            parts = lookup.suggest_parts(rows, text, 1)
            self.assertEqual([x["matches"][0]["rule"] if x["matches"] else None for x in parts], wanted)
            self.assertNotIn("PrivateSentinel", json.dumps(parts))
        self.assertFalse(lookup.guidance(rows, rule="R84", tags=["医学","细胞生物学"]))

    def test_cues_for_source_and_wording(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for note, wanted in (
            ("Was this measured directly? Report the probability of observing an event.", {"R76", "R77"}),
            ("实测还是推断？至少观察到一次的把握有多大？", {"R76", "R77"}),
            ("The title remains too broad. Can you exclude training data contamination?", {"R78", "R79"}),
            ("是否需要修改标题？评测污染怎么排除？", {"R78", "R79"}),
            ("Which citation supports this sentence? Is this an upper or lower limit?", {"R80", "R81"}),
            ("这处错引会让人以为不等号写反。", {"R80", "R81"}),
            ("Were these the same individuals? What about a different data source?", {"R82", "R83"}),
            ("两次问卷是同一批人吗？换一套数据呢？", {"R82", "R83"})):
            self.assertTrue(wanted <= {r["rule"] for r in lookup.suggest(rows, note)}, note)
        for note, avoid in (("We estimated the actual hardwareX losses.", "R76"),
                            ("The title page is missing.", "R78"), ("Please cite this.", "R80"),
                            ("Were these measurement errors?", "R81"), ("Time series.", "R82")):
            self.assertNotIn(avoid, [r["rule"] for r in lookup.suggest(rows, note)])


    def test_guidance_conditions_are_separate_from_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            def query(*args):
                return run("case_lookup", tmp, "--guidance", *args)
            data = query("--limit", "100")
            self.assertEqual(data["rules"], len(data["matches"]))
            self.assertGreaterEqual(data["rules"], 25)
            self.assertEqual(set(r["topic"] for r in data["matches"]), set("ABCDEFG"))
            for q in data["matches"]:
                self.assertEqual(set(q), {"rule", "topic", "contexts"} |
                                 {f + lang for f in ("cue", "check", "action", "limit") for lang in ("_en", "_zh")})
                self.assertTrue(all(q.values()))
            self.assertNotIn("papers", data)
            self.assertEqual(query("--limit", "0")["matches"], [])
            self.assertEqual(query("--limit", "0")["rules"], data["rules"])
            for text in ("finalized", "定稿"):
                self.assertIn("R18", [r["rule"] for r in query("--contains", text)["matches"]])
            result = query("--discipline", "Agriculture", "--topic", "C")
            self.assertIn("R24", [r["rule"] for r in result["matches"]])
            self.assertEqual(query("--rule", "r07", "--discipline", "工学", "--discipline", "Computing")["rules"], 1)
            self.assertEqual(query("--rule", "r07", "--discipline", "工学", "--discipline", "农业科学")["rules"], 0)
            self.assertEqual(query("--rule", "R07", "--topic", "C")["rules"], 0)
            self.assertEqual(query("--topic", "B", "--contains", "some-unmatched-term")["rules"], 0)
            for arg in (("--journal", "Nature"), ("--catalog", "absent"), ("--basis", "manual"),
                        ("--feedback", "general"), ("--article-type", "article"), ("--issue", "D03.1"),
                        ("--study", "medical"), ("--discipline", "工学", "--discipline", "n/a"),
                        ("--strategy", "Add analysis"), ("--unlabelled",)):
                run("case_lookup", tmp, "--guidance", *arg, bad=True)
            for arg in (("--contains", "trial"), ("--rule", "R01")):
                run("case_lookup", tmp, *arg, bad=True)

    def test_journal_example_boundaries(self):
        directory = dest / "references"
        def ask(journal, name=""):
            return lookup.journal_guide(directory, journal, name)
        for name in lookup.JOURNALS:
            data = ask("  " + name.upper().replace(" ", "　") + " ")
            self.assertTrue(data["journal_found"])
            self.assertIn("刊规", data["scope"])
            self.assertEqual([(r["journal"], r["example"], r["type_relation"]) for r in data["matches"]],
                             [(name, "A", "unrequested"), (name, "B", "unrequested")])
            self.assertTrue(all(r["zh"] and r["en"] for r in data["matches"]))
            def fields(record):
                if isinstance(record, dict):
                    yield from record.keys()
                    record = record.values()
                elif not isinstance(record, list):
                    return
                for entry in record:
                    yield from fields(entry)
            self.assertFalse({"doi", "ordinal", "papers", "total", "score", "policy"} & set(fields(data)))
        for name in ("Nature M", "Nat.", "Nature Example", "私有刊名"):
            data = ask(name, "注册报告")
            self.assertFalse(data["journal_found"])
            self.assertEqual(data["matches"], [])
            self.assertEqual(data["format_guide"]["article_type"], "Registered Report")
            self.assertNotIn(name, json.dumps(data, ensure_ascii=False))
        self.assertEqual([r["type_relation"] for r in ask("Nature Food", "资源稿")["matches"]], ["different", "same"])
        self.assertEqual(ask("Nature", "Article")["matches"][0]["type_relation"], "unconfirmed_example")
        unknown = ask("Nature", "Response letter")
        self.assertEqual(unknown["format_status"], "unknown")
        self.assertIsNone(unknown["format_guide"])
        self.assertEqual(set(r["type_relation"] for r in unknown["matches"]), {"unknown_type"})

    def test_journal_lookup_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = ("--journal-guide", "--journal", "Nature Food")
            data = run("case_lookup", tmp, *first, "--article-type", "Resource")
            self.assertEqual(data["matches"][1]["rule"], "R12")
            self.assertEqual(data["matches"][0]["type_relation"], "different")
            self.assertIn("papers", run("case_lookup", tmp, "--journal", "Nature"))
            for args in (("--catalog", "absent"), ("--topic", "A"), ("--format-guide",), ("--issue", "D03.1"),
                         ("--discipline", "医学"), ("--suggest",), ("--guidance",), ("--limit", "15"),
                         ("--by-clause",), ("--rule", "R05"), ("--article-type", " ")):
                run("case_lookup", tmp, *first, *args, bad=True)
            run("case_lookup", tmp, "--journal-guide", bad=True)
            run("case_lookup", tmp, "--journal-guide", "--journal", "  ", bad=True)

    def test_journal_rejects_malformed_prompts(self):
        rules = lookup.read_guidance(dest / "references" / "patterns.md")
        text = (dest / "references" / "journals.md").read_text(encoding="utf-8")
        row, other = [line for line in text.splitlines() if line.startswith("| Nature Food |")][:2]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journals.md"
            for bad in ("", row + "\n" + row, row.replace("Nature Food", "Unknown"), row.replace("| A |", "| B |"),
                        row.replace("R02", "R99"), row.replace("R02", "R03"), row.replace("Article", "Letter"),
                        row.replace("Article", "Other"), row.replace(row.split("|")[4], "中文"),
                        row.replace(row.split("|")[4], other.split("|")[4]), row[:-1], row.replace("R02", "")):
                path.write_text(text.replace(row, bad, 1), encoding="utf-8")
                with self.assertRaises(ValueError):
                    lookup.read_journals(path, rules)

    def test_format_questions_and_type_identity(self):
        rules = lookup.read_guidance(dest / "references" / "patterns.md")
        entries = lookup.read_formats(dest / "references" / "formats.md", rules)
        self.assertEqual(len(entries), 7)
        for row in entries:
            for name in [row["article_type"], row["label_zh"], *lookup.FORMATS[row["article_type"]]]:
                self.assertEqual(lookup.for_format(entries, name), [row])
            for lang in ("en", "zh"):
                self.assertEqual(set(row[lang]), {"question", "action", "limit"})
        self.assertEqual(lookup.for_format(entries, "ARTICLES")[0]["article_type"], "Article")
        for name in ["Nature", "Reader Comment", "Response Letter", "来信", "研究", "Review", "Unknown"]:
            self.assertEqual(lookup.for_format(entries, name), [])
        with self.assertRaises(ValueError):
            lookup.for_format(entries, "  ")

    def test_format_guide_is_separate_from_corpus_and_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            def query(*args):
                return run("case_lookup", tmp, "--format-guide", *args)
            self.assertEqual(query()["formats"], 7)
            self.assertEqual(query("--limit", "0")["matches"], [])
            for name, code in [("技术报告", "R02"), ("brief communication", "R57"),
                               ("注册报告", "R18"), ("Analysis", "R12"), ("resource", "R16")]:
                data = query("--article-type", name)
                self.assertEqual(data["formats"], 1)
                self.assertIn(code, data["matches"][0]["rules"])
                self.assertNotIn("doi", data["matches"][0])
                self.assertIn("刊规", data["scope"])
            self.assertEqual(query("--article-type", "来信")["formats"], 0)
            for args in (("--catalog", "absent"), ("--topic", "A"), ("--issue", "D03.1"),
                         ("--discipline", "医学"), ("--suggest",), ("--guidance",),
                         ("--journal", "Nature"), ("--rule", "R05"), ("--limit", "-1")):
                run("case_lookup", tmp, "--format-guide", *args, bad=True)

    def test_broken_format_table_rejected(self):
        rules = lookup.read_guidance(dest / "references" / "patterns.md")
        text = (dest / "references" / "formats.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "formats.md"
            en = next(t for t in text.splitlines() if t.startswith("| Resource |"))
            for bad in [text.replace(en, "", 1), text.replace(en, en + "\n" + en),
                        text.replace(en, en.replace("R16", "R99")), text.replace(en, en.replace("R16", "R02")),
                        text.replace(en, en.replace("Resource", "Letter")), text.replace(en, en.replace("R16", "R16 R16")),
                        text.replace(en, en.rsplit("|", 2)[0] + "|"), text.replace(en, en.replace(en.split("|")[3], " "))]:
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    lookup.read_formats(path, rules)

    def test_different_evidence_behind_similar_requests(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for note, wanted in (
                ("请比较变异程度和最终比例。", {"R51", "R56"}),
                ("Report each component separately and explain the added predictive value.", {"R53", "R55"}),
                ("If data are available, show variation across cross-validation folds.", {"R57", "R52"}),
                ("Can we get restricted access during review? The labels overlap.", {"R54", "R58"})):
            self.assertTrue(wanted <= {r["rule"] for r in lookup.suggest(rows, note)})

    def test_combined_requests_and_limits(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for note, wanted in (
                ("Compare both variants under each condition, with and without this component.", {"R59", "R64"}),
                ("每个组合都要比较吗？要不要移除组件？", {"R59", "R64"}),
                ("Were the labels in reverse order in all experiments?", {"R60", "R66"}),
                ("每个样本的先后顺序都标反了吗？", {"R60", "R66"}),
                ("Were the negative examples used for display?", {"R61", "R63"}),
                ("可视化参数影响负样本吗？", {"R61", "R63"}),
                ("Does the tutorial need an external package?", {"R62", "R65"}),
                ("教程里还要用外部工具吗？", {"R62", "R65"})):
            self.assertTrue(wanted <= {r["rule"] for r in lookup.suggest(rows, note)}, note)

    def test_definition_and_scope_cues(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for note, wanted in (
                ("Was the boundary value first detected later?", {"R67", "R69"}),
                ("观察值恰好等于界限时算入首次检出吗？", {"R67", "R69"}),
                ("Which relationship is implied by the correlation between these labels?", {"R68", "R70"}),
                ("这个因果动词只根据相关系数得出吗？", {"R68", "R70"}),
                ("Does each dot have a correct callout?", {"R71", "R72"}),
                ("各分图的表号都正确吗？", {"R71", "R72"}),
                ("I recommend acceptance after you specify which groups were compared.", {"R73", "R74"}),
                ("建议接收，另请说明哪两组之间有差异。", {"R73", "R74"}),
                ("How can a percentage exceed 100%?", {"R75"}),
                ("为何会超过１００％？", {"R75"})):
            self.assertTrue(wanted <= {r["rule"] for r in lookup.suggest(rows, note)}, note)
        for note in ("收入超过100万元", "The sample should exceed 100 people.", "Temperature below zero",
                     "greater than 1000%", "请新增100条"):
            self.assertNotIn("R75", [r["rule"] for r in lookup.suggest(rows, note)])

    def test_specific_phrases_rank_ahead_of_embedded_cues(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        for sample, first, other in (("因果动词", "R68", "R10"), ("互换横纵轴", "R70", "R13"),
                                     ("causal language", "R68", "R10")):
            got = [r["rule"] for r in lookup.suggest(rows, sample)]
            self.assertEqual(got[0], first)
            self.assertIn(other, got)
            self.assertEqual(lookup.suggest_parts(rows, sample, 1)[0]["matches"][0]["rule"], first)
        self.assertEqual(lookup.suggest(lookup.guidance(rows, topic="G"), "互换横纵轴")[0]["rule"], "R13")

    def test_local_segments(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        note = ("1. See Fig. B at 1.25 units, e.g. Tutorial data. Can we run an ablation?\n"
                "2. 请再核实；\n每个样本都用外部工具吗？！第三点。")
        parts = lookup.suggest_parts(rows, note, limit=1)
        self.assertEqual([p["segment"] for p in parts], [1, 2, 3, 4, 5])
        self.assertEqual([[r["rule"] for r in p["matches"]] for p in parts],
                         [["R65"], ["R64"], [], ["R62"], []])
        self.assertEqual(parts[3]["rules"], 2)
        self.assertEqual(lookup.suggest_parts(rows, "External package? 教程", 0),
                         [dict(segment=i, rules=1, matches=[]) for i in (1, 2)])
        self.assertEqual(lookup.suggest_parts(rows, "negative? examples")[0]["rules"], 0)
        long_note = ("background " * 24 + "?\n") * 55 + "Training overlap?\nUnmatchedSentinel"
        self.assertGreater(len(long_note), 12000)
        all_parts = lookup.suggest_parts(iter(rows), long_note, 1)
        self.assertEqual([p["segment"] for p in all_parts], list(range(1, 58)))
        self.assertEqual(all_parts[-2]["rules"], 2)
        self.assertEqual(all_parts[-1]["rules"], 0)
        for bad in ("", " !?! ", None, "a" * 12001, "x\0y", "short?\n" + "a" * 12001):
            with self.assertRaises(ValueError):
                lookup.suggest_parts(rows, bad)
        for bad_limit in (-1, True, "2"):
            with self.assertRaises(ValueError):
                lookup.suggest_parts(rows, "abc", bad_limit)

    def test_local_comment_cues(self):
        rows = lookup.read_guidance(dest / "references" / "patterns.md")
        self.assertEqual(set(lookup.CUES), {r["rule"] for r in rows})
        for rule, aliases in lookup.CUES.items():
            terms = aliases.split("|")
            self.assertTrue(any("a" <= x[0] <= "z" for x in terms))
            self.assertTrue(any("\u4e00" <= x[0] <= "\u9fff" for x in terms))
            for token in (terms[0], terms[-1]):
                with self.subTest(rule=rule, token=token):
                    self.assertIn(rule, [x["rule"] for x in lookup.suggest(rows, token)])
        for sample, wanted in (
            ("The subgroup seems under-powered. Why do the denominators differ?", {"R26", "R41"}),
            ("功效分析和统计效力都要报告吗？还需要重复测量吗？", {"R26", "R36"}),
            ("请确认已提交的报告表，解释组间人数和配对样本", {"R18", "R41", "R49"}),
            ("Power consumption and supercomputing power are described.", set()),
            ("This was not a question about statistical power. Please clarify the cutoff.", {"R02"}),
            ("The reporting summary refers to an unreported outcome.", {"R37", "R49"}),
            ("Can this be attributed to one component? Was there a causality assessment?", {"R50", "R10"}),
            ("ＦＤＲ and fine‑tuning", {"R04", "R42"}),
            ("comparators are cited, not finalizedness", set()),
            ("It remains unclear.", set()),
        ):
            self.assertEqual({r["rule"] for r in lookup.suggest(rows, sample)}, wanted, sample)
        for bad in (None, " ", 1, "\0", "a" * 12001):
            with self.assertRaises(ValueError):
                lookup.suggest(rows, bad)

    def test_private_comment_stdin_does_not_echo(self):
        sentinel = "UnpublishedTestSentinel_571"
        with tempfile.TemporaryDirectory() as tmp:
            def ask(note, *args, bad=False):
                out = subprocess.run([sys.executable, "-I", "-B", str(dest / "scripts" / "case_lookup.py"),
                                      "--suggest", *args], text=True, input=note, capture_output=True, cwd=tmp, timeout=10)
                self.assertNotIn(sentinel, out.stdout + out.stderr)
                self.assertNotIn("Traceback", out.stderr)
                self.assertEqual(out.returncode, 2 if bad else 0)
                self.assertEqual(list(Path(tmp).iterdir()), [])
                return None if bad else json.loads(out.stdout)
            note = sentinel + "\nPlease discuss repeated visits and power calculation."
            parts = ask(note, "--by-clause", "--limit", "1")["segments"]
            self.assertEqual([(p["rules"], len(p["matches"])) for p in parts], [(0, 0), (2, 1)])
            self.assertEqual(ask(note, "--by-clause", "--topic", "A")["segments"][1]["rules"], 0)
            late = ask((sentinel + "?") * 49 + "Training overlap?", "--by-clause", "--limit", "1")["segments"]
            self.assertEqual([s["segment"] for s in late], list(range(1, 51)))
            self.assertTrue(all(s["rules"] == 0 for s in late[:-1]))
            self.assertEqual(late[-1]["rules"], 2)
            ask(sentinel + "?" + "a" * 12001, "--by-clause", bad=True)
            run("case_lookup", tmp, "--by-clause", bad=True)
            for opts in ([], ['--by-clause']):
                part = ask('Training overlap?', '--limit', '1', *opts)
                first = (part['segments'][0] if opts else part)['matches'][0]
                self.assertEqual({first['rule'], *first['same_cues']}, {'R12','R79'})
            found = ask(note)
            self.assertEqual(found["rules"], 2)
            self.assertEqual({r["rule"] for r in found["matches"]}, {"R36", "R26"})
            self.assertTrue(all(r["cues"] and r["limit_zh"] and r["limit_en"] for r in found["matches"]))
            self.assertNotIn("papers", found)
            self.assertEqual(ask(note, "--topic", "A")["rules"], 0)
            self.assertEqual(ask(note, "--discipline", "Cell Biology")["rules"], 1)
            self.assertEqual(ask(note, "--discipline", "Cell Biology", "--discipline", "Medicine")["rules"], 0)
            self.assertEqual(ask(note, "--limit", "0")["matches"], [])
            self.assertEqual(ask(note, "--limit", "1")["rules"], 2)
            self.assertEqual(ask(sentinel)["matches"], [])
            for args in (("--journal", "Nature"), ("--catalog", "unknown.csv"), ("--rule", "R01"),
                         ("--contains", "work"), ("--article-type", "Article")):
                ask(note, *args, bad=True)
            ask("", bad=True)
            ask(sentinel * 700, bad=True)

    def test_bilingual_rule_alignment(self):
        en = "| R01 | C | Medicine | Test | Units | Clarify | Conditional |\n"
        zh = "| R01 | C | 医学 | 检验 | 单位 | 说明 | 限定 |\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "patterns.md"
            for part in ("", zh + zh, zh.replace("R01", "R02"), zh.replace("医学", "工学"),
                         zh.replace("医学", "未知学科"), zh.replace("单位", "unit"), zh.replace("C", "G"),
                         zh.replace("医学", "医学+医学"), zh.replace("医学", "医学/医学"), zh.replace("说明", "")):
                path.write_text("## English\n" + en + "## 中文\n" + part, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "bilingual"):
                    lookup.read_guidance(path)

    def test_catalog_aliases_do_not_conceal_conflicts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "papers.csv"
            header = "DOI,论文DOI,journal,期刊,article_type,文章类型,title,题名,study,研究设计,学科,discipline_basis,学科依据\n"
            vals = "10.0000/foo,https://doi.org/10.0000/FOO,ABC,abc,Articles,Article,Title,title,Model,model,医学,manual,Manual"
            path.write_text(header + vals, encoding="utf-8")
            self.assertEqual(lookup.read_catalog(path)[0]["basis"], "manual")
            for before, after in (("FOO", "FOB"), ("abc", "abd"), ("Article,", "Methods,"),
                                  ("title,", "other,"), ("model,", "other,"), ("Manual", "source")):
                path.write_text(header + vals.replace(before, after), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Conflicting aliases"):
                    lookup.read_catalog(path)

    def test_issue_context_and_non_transferable_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            example = run("case_lookup", tmp, "--issue", "d03.1", "--strategy", "补分析", "--feedback", "followup")
            self.assertEqual((example["papers"], example["issues"]), (1, 1))
            item, = example["matches"][0]["issues"]
            self.assertIn("APOE", item["request"])
            self.assertNotIn("APOE", item["first_reply"])
            self.assertIn("APOE", item["follow_up"])
            self.assertIn("APOE", item["follow_up_en"])
            for field in ("request_pages", "first_reply_pages", "follow_up_pages", "remaining", "possible_concern"):
                self.assertTrue(item[field])
            self.assertFalse(run("case_lookup", tmp, "--issue", "D03.1", "--feedback", "specific")["matches"])
            self.assertFalse(run("case_lookup", tmp, "--issue", "D03.1", "--strategy", "调整呈现")["matches"])
            self.assertEqual(run("case_lookup", tmp, "--feedback", "specific")["issues"], 9)
            self.assertEqual(run("case_lookup", tmp, "--feedback", "followup")["issues"], 15)
            self.assertEqual(run("case_lookup", tmp, "--strategy", item["strategies_en"][0],
                                 "--issue", "D03.1")["issues"], 1)
            run("case_lookup", tmp, "--catalog", "no.csv", "--strategy", "补分析", bad=True)

    def test_curation_has_no_raw_fragments_or_source_payload(self):
        data = json.loads((dest / "references/contexts.json").read_text(encoding="utf-8"))
        items = [x for paper in data for x in paper["issues"]]
        self.assertEqual(len({x["id"] for x in items}), len(items))
        self.assertTrue(all(x["first_reply_en"] and x["request"] and x["strategies"] and x["remaining"] for x in items))
        def walk(obj):
            if isinstance(obj, dict):
                self.assertFalse(set(obj) & {"sources", "phrase", "file", "path", "raw", "original_items", "text"})
                for v in obj.values():
                    walk(v)
            if isinstance(obj, list):
                for v in obj:
                    walk(v)
        walk(data)

    def test_case_intersection(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run("case_lookup", tmp, "--discipline", "Medicine", "--discipline", "计算机科学",
                         "--journal", "Nature", "--article-type", "Articles", "--study", "retinal", "--topic", "D")
            self.assertEqual((result["papers"], result["issues"]), (1, 1))
            case, = result["matches"]
            self.assertEqual(case["basis"], "provisional")
            self.assertEqual(case["code"], "D09")
            issue, = case["issues"]
            self.assertEqual(issue["id"], "D09.1")
            self.assertTrue(all(issue[key] for key in ("first_check", "first_check_en", "remaining", "remaining_en")))
            self.assertFalse(run("case_lookup", tmp, "--discipline", "农学")["matches"])
            run("case_lookup", tmp, "--unlabelled", "--discipline", "医学", bad=True)

    def test_catalog_filters_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.csv"
            path.write_text("doi,学科,期刊,文章类型,研究设计\n10.9999/a,工程,Example,Article,validation\n"
                            "doi:10.9999/A,农业科学,Example,Articles,\n10.9999/b,,Example,Review,\n", encoding="utf-8-sig")
            result = run("case_lookup", tmp, "--catalog", "catalog.csv", "--discipline", "Engineering",
                         "--discipline", "农学", "--article-type", "article", "--study", "val")
            self.assertEqual(result["papers"], 1)
            self.assertEqual(result["matches"][0]["doi"], "10.9999/a")
            self.assertEqual(run("case_lookup", tmp, "--catalog", "catalog.csv", "--unlabelled")["papers"], 1)
            run("case_lookup", tmp, "--catalog", "catalog.csv", "--topic", "D", bad=True)
            with path.open("a", encoding="utf-8") as stream:
                stream.write("10.9999/a,医学,Other,Review,\n")
            run("case_lookup", tmp, "--catalog", "catalog.csv", bad=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".zip"):
        ARCHIVE = sys.argv.pop(1)
    unittest.main()
