"""Test matching actual passages, minimal edits and PDF placement. / 修稿交付一致性测试。"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPERS = ROOT / "academic-response" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, HELPERS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rc, marks, fig = map(load, ("reply_check", "revision_marks", "figure_check"))


def call(task, payload, *args):
    data = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run([sys.executable, "-I", "-B", task.__file__, *map(str, args)],
                          input=data, capture_output=True, text=True, timeout=15)


class Claims(unittest.TestCase):
    def setUp(self):
        self.claim = "We added precision and recall."
        self.job = dict(reply=[1, 1], after=[1, 1, 1], marked=True, added=["precision", "recall"])

    def test_two_terms_and_two_places_independent(self):
        evidence = ["We show **precision and recall**.", "We show **precision**.\nNotes mention recall."]
        plan = [self.job, dict(self.job, after=[2, 1, 1])]
        out = rc.check(self.claim, evidence, plan)
        self.assertEqual(out["flagged_checks"], [2])
        self.assertEqual([t["findings"] for t in out["checks"][1]["anchors"]], [[], ["missing_in_current"]])
        self.assertFalse(out["meaning_verified"])
        self.assertFalse(out["coverage_verified"])
        self.assertTrue(out["manual_review_required"])

    def test_struck_word_is_never_current_evidence(self):
        row = rc.check(self.claim, ["~~recall~~ **precision**"], [self.job])["checks"][0]
        self.assertEqual(row["anchors"][0]["findings"], [])
        self.assertEqual(row["anchors"][1]["findings"], ["missing_in_current", "already_in_original"])

    def test_existing_is_not_new_and_renumbering_is_local(self):
        old = "precision and recall in Fig. 6a"
        now = "precision and recall in Fig. 8a"
        job = dict(reply=[1, 1], before=[1, 1, 1], after=[2, 1, 1],
                   added=["precision", "Fig. 8a"], removed=["Fig. 6a"], keep=["recall"])
        r = rc.check("Fig. 6a became Fig. 8a and we added precision.", [old, now], [job])
        self.assertEqual([a["findings"] for a in r["checks"][0]["anchors"]],
                         [["already_in_original"], [], [], []])

    def test_lost_direction_and_new_term(self):
        source = "For group B, below 20% was the criterion."
        new = "For group B, 20% was the criterion for exclusion."
        job = dict(reply=[1, 1], before=[1, 1, 1], after=[2, 1, 1], added=["exclusion"], keep=["below 20%"])
        r = rc.check("We specified exclusion.", [source, new], [job])
        self.assertEqual(r["checks"][0]["anchors"][1]["findings"], ["missing_in_current"])

    def test_missing_in_letter_is_not_hidden_by_manuscript(self):
        r = rc.check("We added precision.", ["**precision and recall**"], [self.job])
        self.assertEqual(r["checks"][0]["anchors"][1]["findings"], ["absent_in_reply"])

    def test_remaining_deletion_and_false_old_reference(self):
        job = dict(reply=[1, 1], before=[1, 1, 1], after=[2, 1, 1], removed=["blue", "brown"])
        out = rc.check("We removed blue and brown.", ["Red blue", "blue"], [job])
        self.assertEqual([a["findings"] for a in out["checks"][0]["anchors"]],
                         [["remains_in_current"], ["missing_in_original"]])

    def test_explicit_qualifications_require_a_read(self):
        for variant in ["We did not test precision.", "We plan to test precision.", "If precision rises.",
                        "All sites have precision.", "We would add precision.", "We haven't measured precision."]:
            job = dict(reply=[1, 1], after=[1, 1, 1], present=["precision"])
            out = rc.check("We report precision.", [variant], [job])
            self.assertIn("read_scope_status_or_negation", out["checks"][0]["review_reasons"])

    def test_repeated_anchor_does_not_guarantee_meaning(self):
        out = rc.check("Treatment exceeded reference.", ["Reference exceeded treatment."],
                       [dict(reply=[1, 1], after=[1, 1, 1], present=["exceeded"])])
        self.assertEqual(out["flagged_checks"], [])
        self.assertFalse(out["meaning_verified"])

    def test_retains_uncovered_lines_including_summaries(self):
        letter = "\nWe revised the abstract.\n\nWe report sensitivity.\n\nOther item."
        out = rc.check(letter, ["sensitivity"], [dict(reply=[4, 4], after=[1, 1, 1], present=["sensitivity"])])
        self.assertEqual(out["unmapped_nonempty_lines"], [2, 6])
        self.assertEqual(out["possible_unmapped_actions"], [2])

    def test_matching_keeps_sign_precision_and_boundaries(self):
        for text, anchor in [("0.4", "4"), ("24", "4"), ("-4", "4"), ("−4", "4"), ("4.2", "4"),
                             ("Fig. 1a", "Fig. 1"), ("precision", "Precision"), ("!= 8", "= 8"),
                             ("<= 8", "< 8"), ("kg", "g"), ("25%", "5%")]:
            self.assertFalse(rc.occurs(text, anchor), (text, anchor))
        for text, anchor in [("组别变为对照组。", "对照组"), ("Fig. 6a.", "Fig. 6a"),
                             ("A: -4.2 units.", "-4.2"), ("Δ = 0.4.", "0.4")]:
            self.assertTrue(rc.occurs(text, anchor), (text, anchor))

    def test_separate_state_required_and_wrong_file_rejected(self):
        for row in [dict(self.job, marked=False), dict(self.job, before=[2, 1, 1]),
                    dict(self.job, marked=False, before=[1, 1, 1]), dict(self.job, after=[0, 1, 1]),
                    dict(self.job, after=[1, True, 1]), dict(self.job, reply=[1, 2]),
                    dict(self.job, added=["X", "X"]), dict(self.job, other=True),
                    dict(reply=[1, 1], after=[1, 1, 1], keep=["a"])]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                rc.check(self.claim, ["a **b**"], [row])

    def test_malformed_markup_does_not_turn_into_evidence(self):
        for text in ["~~unclosed", "~~cross\nlines~~", "~~ nested ~~", "~~**mixed**~~", "***repeat***",
                     "**bad** and ~~", "~~**bad~~**", "a **b** <!-- c -->", "before **space ** after"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                rc.project(text)
        job = dict(reply=[1, 1], after=[1, 1, 1], present=["recall"])
        with self.assertRaises(ValueError):
            rc.check(self.claim, ["~~recall~~"], [job])

    def test_file_scope_and_bom_unicode(self):
        with tempfile.TemporaryDirectory() as d:
            one, two = (Path(d) / n for n in ["private_marker.md", "source.txt"])
            one.write_bytes(b"\xef\xbb\xbfWe added precision and recall.\r\n")
            two.write_text("private_marker, **precision and recall**", encoding="utf-8")
            job = call(rc, [self.job], one, two)
            self.assertEqual(job.returncode, 0, job.stderr)
            self.assertEqual(json.loads(job.stdout)["flagged_checks"], [])
            for term in ("private_marker", "precision", "recall"):
                self.assertNotIn(term, job.stdout + job.stderr)
            link = Path(d) / "second.md"
            link.symlink_to(two)
            for payload, path in [([self.job], one), ([self.job], link), ('[{"a":1,"a":2}]', two),
                                  ([dict(self.job, added=[""])], two), ("private_marker", two)]:
                bad = call(rc, payload, one, path)
                self.assertEqual(bad.returncode, 2)
                self.assertFalse(bad.stdout)
                self.assertNotIn("private_marker", bad.stderr)
                self.assertNotIn("Traceback", bad.stderr)

    def test_several_lines_in_one_excerpt(self):
        letter = "We added the observation\nwindow and the site."
        job = dict(reply=[1, 2], after=[1, 1, 2], marked=True, added=["observation window", "site"])
        r = rc.check(letter, ["**observation**\n**window** at the **site**"], [job])
        self.assertEqual(r["flagged_checks"], [])
        self.assertEqual(r["unmapped_nonempty_lines"], [])


class InlineChanges(unittest.TestCase):
    def test_original_and_clean_readings_after_short_edits(self):
        pairs = [
            ("We selected six trials.", "We selected five trials."),
            ("Time was < 40 seconds.", "Time was ≤ 40 seconds."),
            ("The signal remained stable.", "The signal remained stable at night."),
            ("We used the retained trials.", "We used the trials."),
            ("We mailed 12 samples.", "We mailed 14 samples."),
            ("", "Two samples were missing."),
            ("This claim was removed.", ""),
            ("Means were -0.4 and 1.0.", "Means were 0.4 and 1.1."),
        ]
        for old, new in pairs:
            rendered = marks.render(old, new)
            actual = tuple(marks.tidy(s) for s in rc.project(rendered))
            self.assertEqual(actual, (old, new))

    def test_shared_text_stays_plain(self):
        common = "A record is one independent measurement at a specified time. " * 15
        rendered = marks.render(common + "Count was 35.", common + "Count was 33.")
        self.assertTrue(rendered.startswith(common))
        self.assertEqual(rendered.count("~~"), 2)
        self.assertIn("~~35~~ **33**", rendered)
        self.assertNotIn("~~Count", rendered)

    def test_sign_and_comparison_stay_with_numbers(self):
        self.assertEqual(marks.render("We removed values > 55 s.", "We removed values ≥ 55 s."),
                         "We removed values ~~> 55~~ **≥ 55** s.")
        self.assertEqual(marks.render("We report +0.9 g.", "We report -0.9 g."),
                         "We report ~~+0.9~~ **-0.9** g.")

    def test_unchanged_and_distant_edits(self):
        self.assertEqual(marks.render("No change.", "No change."), "No change.")
        phrase = marks.render("We used 40 positions in each of the three samples.",
                              "We used 20 positions in each of the four samples.")
        self.assertIn("~~40~~ **20** positions in each of the ~~three~~ **four**", phrase)

    def test_nested_markup_and_ambiguous_edits_stop(self):
        for original in ["**existing bold**", "~~struck~~", "x_y", "<a>hidden</a>",
                         "a\nb", "x * y", "[Example](url)", "multiple  spaces"]:
            with self.subTest(original=original), self.assertRaises(ValueError):
                marks.render(original, "Corrected.")
        with self.assertRaises(ValueError):
            marks.render("Same.", "Same?")

    def test_cli_outputs_only_the_passages_for_a_valid_batch(self):
        out = call(marks, [dict(old="A gray line.", new="A blue line.")])
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), "A ~~gray~~ **blue** line.")
        bad = call(marks, [dict(old="private_marker", new="safe"), dict(old="bad")])
        self.assertEqual(bad.returncode, 2)
        self.assertFalse(bad.stdout)
        self.assertNotIn("private_marker", bad.stderr)


class Box:
    def __init__(self, x, y, w, h):
        self.x0, self.y0, self.width, self.height = x, y, w, h
        self.x1 = x + w
        self.y1 = y + h


class Screening(unittest.TestCase):
    def test_screen_uses_fraction_of_smaller_and_page_geometry(self):
        scan = fig.overlap_hints([Box(20, 20, 32, 10), Box(40, 20, 20, 10)], Box(0, 0, 100, 100))
        self.assertEqual(scan["pairs"], [{"box_indices": [1, 2], "page_region": [.4, .2, .52, .3],
                                           "smaller_box_fraction": .6}])
        self.assertFalse(scan["truncated"])

    def test_touching_and_small_vertical_intersection(self):
        scan = fig.overlap_hints([Box(10, 10, 30, 10), Box(40, 10, 50, 10),
                                  Box(10, 18, 30, 10)], Box(0, 0, 100, 100))
        self.assertEqual(scan["pairs"], [])

    def test_search_budget_is_explicit(self):
        page = Box(0, 0, 1000, 1000)
        for boxes in ([Box(30, 20, 60, 10)] * 18, [Box(i * 2, 10, 1, 10) for i in range(350)]):
            scan = fig.overlap_hints(boxes, page)
            self.assertTrue(scan["truncated"])
            self.assertLessEqual(len(scan["pairs"]), 24)


@unittest.skipUnless(importlib.util.find_spec("pymupdf"), "PyMuPDF required")
class PaintedPDF(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "source.pdf"

    def draw(self, x, *, angle=0, opacity=1, lead=0):
        import pymupdf as pdf
        with pdf.open() as doc:
            p = doc.new_page(width=215, height=100)
            p.insert_text((21, 32), "North", fontsize=17)
            p.insert_text((x, 32 + lead), "East", fontsize=17, fill_opacity=opacity)
            p.set_rotation(angle)
            doc.save(self.out, no_new_id=True)

    def read(self, region=None, **extra):
        return fig.read_pdf(self.out, 1, region, labels=[], width_mm=96, min_pt=None, min_ppi=None, **extra)

    def test_same_baseline_can_merge_in_extracted_text(self):
        self.draw(50)
        row = self.read()
        self.assertIn("possible_text_overlap", row["review_reasons"])
        scan = row["text_overlap_screen"]
        self.assertEqual(scan["basis"], "painted_runs")
        self.assertEqual(len(scan["pairs"]), 1)
        self.assertNotIn("North", json.dumps(row))

    def test_clean_shared_baseline(self):
        self.draw(135)
        self.assertNotIn("possible_text_overlap", self.read()["review_reasons"])

    def test_overlapping_invisible_print_never_counts_as_a_collision(self):
        self.draw(48, opacity=0)
        row = self.read()
        self.assertNotIn("possible_text_overlap", row["review_reasons"])

    def test_overlap_in_just_one_panel(self):
        self.draw(48, lead=3)
        self.assertIn("possible_text_overlap", self.read([0, 0, .5, 1])["review_reasons"])
        self.assertNotIn("possible_text_overlap", self.read([.5, 0, 1, 1])["review_reasons"])

    def test_display_rotation_changes_location(self):
        self.draw(48, angle=90)
        result = self.read()
        box = result["text_overlap_screen"]["pairs"][0]["page_region"]
        self.assertTrue(.6 < box[0] < box[2] < .85)
        self.assertTrue(.2 < box[1] < box[3] < .3)


if __name__ == "__main__":
    unittest.main()
