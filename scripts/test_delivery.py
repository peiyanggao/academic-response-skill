"""Exercise source coverage and the actual delivered reading. / 测试原意见覆盖与最终交件。"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "academic-response" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(tool, args, data=b""):
    return subprocess.run([sys.executable, "-I", "-B", str(TOOLS / (tool + ".py")), *map(str, args)],
                          input=data, cwd=tempfile.gettempdir(), capture_output=True, timeout=12)


rc = load("reply_check")
marks = load("revision_marks")


class Display(unittest.TestCase):
    def test_reject_intraword_delimiters(self):
        for v in ["Rate~~, once low~~ rose.", "Run~~; details below~~.", "X**name**y", "leaf~~s~~",
                  "word~~old~~ **new**.", "~~x~~**y**", "**x**~~y~~", "~~x~~_y"]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                rc.project(v)

    def test_reject_bare_approximations(self):
        for v in ["~3 N, ~~late~~ **early** (~ 1 N).", "~~~6 days~~ **7 days**", "~~old~~ **~3**",
                  "a ~~m~~ **s** ~1", "start ~3\n**valid**\n~ 45"]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                rc.project(v)

    def test_escaped_science_values_read_back(self):
        self.assertEqual(rc.project(r"\~4 ppm ~~at \~2 h~~ **at \~8 h**."),
                         ("~4 ppm at ~2 h.", "~4 ppm at ~8 h."))

    def test_external_boundaries_supported(self):
        self.assertEqual(rc.project("The sample ~~, formerly pooled,~~ grew."), ("The sample, formerly pooled, grew.", "The sample grew."))
        self.assertEqual(rc.project("(**A**) and [~~p~~ **q**]"), ("() and [p]", "(A) and [q]"))

    def test_actual_reading_takes_precedence(self):
        job = dict(reply=[1, 1], after=[1, 1, 1], live=[2, 1, 1], marked=True, added=["spring"], keep=["41 m"])
        v = rc.check("We added spring.", ["41 m in ~~July~~ **spring**.", "4 m in June."], [job])
        q = v["checks"][0]
        self.assertIn("rendered_text_differs", q["review_reasons"])
        self.assertEqual([a["findings"] for a in q["anchors"]], [["missing_in_current"], ["missing_in_current"]])
        self.assertEqual(q["live_location"], [2, 1, 1])

    def test_mismatch_outside_anchor(self):
        job = dict(reply=[1, 1], after=[1, 1, 1], live=[2, 1, 1], marked=True, added=["spring"])
        q = rc.check("We added spring.", ["41 m in ~~July~~ **spring**.", "4 m in spring."], [job])["checks"][0]
        self.assertIn("rendered_text_differs", q["review_reasons"])
        self.assertFalse(q["anchors"][0]["findings"])

    def test_reject_live_self_reference_and_markup(self):
        job = dict(reply=[1, 1], after=[1, 1, 1], marked=True, present=["new"])
        for data in [dict(job, live=[1, 1, 1]), dict(job, live=[2, 1, 1]),
                     dict(job, live=[2, 1, 1], marked=False), dict(job, live=[8, 1, 1])]:
            with self.assertRaises(ValueError):
                rc.check("new", ["~~old~~ **new**", "**new**"], [data])

    def test_live_reading_clean_and_exact(self):
        task = dict(reply=[1, 1], after=[1, 1, 1], live=[2, 1, 1], marked=True, added=["summer"])
        q = rc.check("We added summer.", ["The ~~fall~~ **summer** sample.", "The summer sample."], [task])
        self.assertEqual(q["flagged_checks"], [])
        self.assertFalse(q["meaning_verified"])

    def test_joint_destinations_prompt_follow_up(self):
        r = rc.check("We added light to Methods and the caption.", ["**light**"],
                     [dict(reply=[1, 1], after=[1, 1, 1], marked=True, added=["light"])])
        self.assertIn("review_each_destination",r["checks"][0]["review_reasons"])

    def test_new_and_old_output_are_not_interchangeable(self):
        v = marks.inspect_pair(dict(old="Yield was 15.", new="Yield was 25.", marked="Yield was ~~15~~ **25**.",
                                    html="<p>Yield was <del>25</del> <strong>15</strong>.</p>"))
        self.assertIn("rendered_new_differs", v["findings"])
        self.assertIn("rendered_old_differs", v["findings"])

    def test_renderer_losing_unedited_text(self):
        item = dict(old="At ~8 ms it grew.", new="At ~8 ms it fell.", marked=r"At \~8 ms it ~~grew~~ **fell**.",
                    html="<p>At <del>~8 ms it </del><del>grew</del> <strong>fell</strong>.</p>")
        self.assertIn("rendered_new_differs", marks.inspect_pair(item)["findings"])

    def test_same_clean_text_lost_marks(self):
        item = dict(old="cold", new="warm", marked="~~cold~~ **warm**", html="<del>cold</del> warm")
        self.assertIn("rendered_marks_differ", marks.inspect_pair(item)["findings"])

    def test_same_clean_text_changed_boundaries(self):
        item = dict(old="left side", new="right side", marked="~~left~~ **right** side",
                    html="<p><del>left side</del> <strong>right side</strong></p>")
        self.assertIn("rendered_marks_differ", marks.inspect_pair(item)["findings"])

    def test_html_entities_are_display_characters(self):
        item = dict(old="At < 8 m.", new="At ≤ 8 m.", marked="At ~~< 8~~ **≤ 8** m.",
                    html="<p>At <del>&lt; 8</del> <strong>≤ 8</strong> m.</p>")
        v = marks.inspect_pair(item)
        self.assertEqual(v["findings"], [])
        self.assertTrue(v["render_supplied"])
        self.assertFalse(v["meaning_verified"])

    def test_no_render_means_unverified(self):
        item = dict(old="m", new="s", marked="~~m~~ **s**")
        v = marks.inspect_pair(item)
        self.assertFalse(v["render_supplied"])
        self.assertIn("unverified_render",v["findings"])

    def test_no_hidden_markup_in_html(self):
        for html in ["<script>secret()</script>", "<del>m<strong>s</strong></del>",
                     "<del>m</del><strong style='display:none'>s</strong>", "<del>m", "<i>s</i>",
                     "<img src='local.jpg'>", "<p>a</p><p>b</p>"]:
            item = dict(old="m", new="s", marked="~~m~~ **s**", html=html)
            self.assertIn("inspect_render_manually", marks.inspect_pair(item)["findings"], html)

    def test_unsafe_input_is_not_certified(self):
        for s in ["A~~, if red,~~ grows.", "**Unbalanced.", "A ~3 cm ~~stem~~ **sprig**."]:
            v = marks.inspect_pair(dict(old="n",new="m",marked=s))
            self.assertIn("unsafe_inline_marks",v["findings"])

    def test_cli_issues_include_no_content(self):
        data = [dict(old="privateword",new="right",marked="~~privateword~~ **right**",html="<del>privateword</del>")]
        res = run("revision_marks",["--inspect"],json.dumps(data).encode())
        self.assertEqual(res.returncode,0,res.stderr)
        self.assertNotIn(b"privateword",res.stdout+res.stderr)
        self.assertEqual(json.loads(res.stdout)["flagged_pairs"],[1])

    def test_marks_can_keep_and_edit_approximation_signs(self):
        pairs=[("At ~8 s.", "At ~9 s."), ("At ~ 8 s.", "At ~ 9 s."), ("At ~8 s.", "At 8 s."),
               ("Time ~4 min, then ~2 min.", "Time ~4 min, then ~3 min."), ("About 6 m.", "~6 m.")]
        for a,b in pairs:
            v=marks.render(a,b)
            self.assertEqual(rc.project(v),(a,b))
            self.assertIn(r"\~",v)

    def test_unsupported_syntax_in_generator(self):
        for raw in ("un~clear data", "a ~~ b", "x ~ y", "x~~y", "~factor", "a ~"):
            with self.assertRaises(ValueError):
                marks.render(raw,"simple.")

    def test_audit_math_keeps_inequality_period_and_decimal(self):
        old="Stratum 1.2: mean ≤ 50.0 units."
        new="Stratum 1.2: mean < 50.0 units."
        self.assertEqual(rc.project(marks.render(old,new)),(old,new))
        self.assertIn("rendered_new_differs",marks.inspect_pair(dict(old=old,new=new,marked=marks.render(old,new),
            html="<p>Stratum 1.2: mean <del>≤ 50.0</del> <strong>&lt; 50</strong> units.</p>"))["findings"])


class OriginalPassage(unittest.TestCase):
    def inspected(self, old, blocks):
        return marks.inspect_pair(dict(old=old, new="Replacement", source_blocks=blocks,
            marked="~~"+old+"~~ **Replacement**",
            html="<p><del>"+old+"</del> <strong>Replacement</strong></p>"))

    def test_source_independent_of_valid_markup(self):
        z=self.inspected("The lake froze in April.", ["The lake thawed in April."])
        self.assertEqual(z["findings"], ["original_not_in_one_block"])
        self.assertTrue(z["source_blocks_supplied"])
        self.assertFalse(z["source_layout_verified"])

    def test_unrelated_fragments_cannot_be_joined(self):
        z=self.inspected("Water rose.", ["Water", "rose."])
        self.assertIn("original_not_in_one_block", z["findings"])

    def test_deleted_gap_at_repeated_word(self):
        z=self.inspected("North averaged six.", ["North averaged four. South averaged six."])
        self.assertIn("original_not_in_one_block", z["findings"])

    def test_anchor_disambiguates_repeated_text(self):
        blocks=["The east route was open.", "The west route was open."]
        self.assertEqual(self.inspected("route was open.", blocks)["findings"],
                         ["ambiguous_original_location"])
        self.assertEqual(self.inspected("east route was open.", blocks)["findings"], [])
        self.assertEqual(self.inspected("open", ["open or open"])["findings"],
                         ["ambiguous_original_location"])

    def test_soft_wrap_and_punctuation_spacing(self):
        row=self.inspected("North averaged six.", ["North\naveraged   six ."])
        self.assertFalse(row["findings"])
        self.assertTrue(row["manual_review_required"])

    def test_preserve_sign_numeric_boundary_and_label(self):
        for new, orig in [("3","13"),("7","7.1"),("6","0.6"),("8","−8"),
                          ("3",".3"),("P2","P20"),("R1","XR1"),("Green","green")]:
            with self.subTest(new=new,orig=orig):
                self.assertTrue(self.inspected(new,[orig])["findings"])
        self.assertFalse(self.inspected("−7.5", ["Range −7.5 to 0"])["findings"])

    def test_visible_caption_in_a_prose_deletion(self):
        s="We sampled Table 9. Field log at noon."
        self.assertIn("inspect_deletion_extent", self.inspected(s,[s])["findings"])
        self.assertFalse(marks.deletion_lines("~~Cells in Table 3 were pooled.~~"))
        self.assertFalse(marks.deletion_lines("**Table 3. New name**"))
        self.assertEqual(marks.deletion_lines("~~图2。观察值~~"),[1])

    def test_long_passage_and_no_deletion(self):
        self.assertEqual(marks.deletion_lines("**new**\n~~"+"a "*81+"b~~\n~~"+"文"*601+"~~"),[2,3])
        z=marks.inspect_pair(dict(old="",new="Added.",marked="**Added.**",
                            html="<strong>Added.</strong>",source_blocks=["Before."]))
        self.assertEqual(z["findings"],[])
        self.assertFalse(z["source_layout_verified"])

    def test_cannot_claim_separate_blocks_are_a_paragraph(self):
        for blocks in [[],None,"bad",[""],["a\fB"],["A\n\nB"],["one"]*65,["x"*16385],[1],["\0"]]:
            with self.subTest(blocks=str(blocks)[:12]), self.assertRaises(ValueError):
                self.inspected("A",blocks)

    def test_missing_source_explicit_and_cli_private(self):
        item=dict(old="value",new="other",marked="~~value~~ **other**")
        self.assertFalse(marks.inspect_pair(item)["source_blocks_supplied"])
        item["source_blocks"]=["confidentialcolumn"]
        proc=run("revision_marks",["--inspect"],json.dumps([item]).encode())
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertNotIn(b"confidentialcolumn",proc.stdout+proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["flagged_pairs"],[1])


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load("review_coverage")

    def setUp(self):
        self.src = "RC1.01 Which item changed?\nRC1.02 Give timing and interval.\nRC2.02 Name the instrument."
        self.letter = "RC1.01\nWe changed the collar.\nRC2.02\nWe describe the gauge."

    def audit(self, letter=None, source=None, plan=None, changes=None):
        return self.c.audit(self.src if source is None else source,
                            self.letter if letter is None else letter, plan, changes)

    def test_inventory_predates_letter(self):
        a = self.c.audit("RC1.1 first\ncontinuation\nRC1.3 last")
        self.assertEqual(a["source_lines"],[1,2,3])
        self.assertEqual(a["unlabelled_lines"],[2])
        self.assertEqual(a["source_headers"],[1,3])
        self.assertIsNone(a["missing_header_lines"])
        self.assertFalse(a["coverage_verified"])

    def test_key_qualifies_speaker(self):
        q = self.audit()
        self.assertEqual(q["missing_header_lines"],[2])
        self.assertFalse(q["coverage_verified"])
        self.assertFalse(q["meaning_verified"])

    def test_short_and_long_ids(self):
        q=self.audit("RC1.10\nWe changed the label.","RC1.1 When?\nRC1.10 Why?")
        self.assertEqual(q["missing_header_lines"],[1])

    def test_heading_spacing_bold_zeroes_and_suffixes(self):
        q=self.audit("### RC1.02a Details\nWe changed the legend.\n**R1.2b**\nFour seconds.",
                     "RC1.2a First\nRC1.2b Second")
        self.assertEqual(q["missing_header_lines"],[])
        self.assertEqual(q["thin_reply_headers"],[])

    def test_source_editor_and_new_round(self):
        text = "Editor\n1. State scope.\nReviewer 1\n1. Date?\nRound 2\nReviewer 1\n1. Outcome?"
        reply= "Reviewer 1\n1. Date\nThe run was in June.\nRound 2\nReviewer 1\n1. Outcome\nIt rose by one."
        q = self.audit(reply,text)
        self.assertEqual(q["missing_header_lines"],[2])

    def test_section_and_plain_ids(self):
        src = "Reviewer 2\nComment 3: Why?\n4) And how?\nReviewer 3\n1. Source?"
        answer = "Reviewer #2\n3. Title\nBecause the site moved.\nReviewer 3\n1. Citation\nWe cited the register."
        q = self.audit(answer,src)
        self.assertEqual(q["missing_header_lines"],[3])
        self.assertEqual(q["unlabelled_lines"],[1,4])

    def test_subpart_is_not_parent(self):
        q = self.audit("RC1.4\nFive days.","RC1.4(a) Count?\nRC1.4(b) Date?")
        self.assertEqual(q["missing_header_lines"],[1,2])

    def test_gratitude_crossreference_and_empty_are_thin(self):
        for msg in ["Thank you.","We thank the reviewer.","Noted.","Done.","See RC2.02.","[TBD]","~~Old answer~~",""]:
            q=self.audit("RC1.01\n"+msg+"\nRC1.02\nThe range is 4–5.\nRC2.02\nWe name it.")
            self.assertIn(1,q["thin_reply_headers"],msg)

    def test_mention_in_a_body_or_quote_never_counts_as_heading(self):
        for x in ["See RC1.02 in the letter.","> RC1.02\n> Eight days.","Here is RC1.02: seven days."]:
            q=self.audit(self.letter+"\n"+x)
            self.assertIn(2,q["missing_header_lines"])

    def test_unanswered_body_is_distinct_from_missing_heading(self):
        q=self.audit("RC1.01\nRC1.02\nSix days.\nRC2.02")
        self.assertEqual(q["missing_header_lines"],[])
        self.assertEqual(q["thin_reply_headers"],[1,4])

    def test_duplicate_positions_are_reported(self):
        q=self.audit(self.letter+"\nRC1.01\nMore detail.",self.src+"\nRC1.01 Again.")
        self.assertEqual(q["repeated_source_headers"],[1,4])
        self.assertEqual(q["repeated_reply_headers"],[1,5])

    def test_unlabelled_and_explicit_omissions_remain_visible(self):
        plan=[dict(source=[1,1],parts=[[2,2]]),dict(source=[2,2],parts=[[4,4],None])]
        q=self.audit(plan=plan)
        self.assertEqual(q["unmapped_source_lines"],[3])
        self.assertEqual(q["unanswered_parts"],[[2,2]])
        self.assertEqual(q["other_point"],[[2,1]])

    def test_opting_out_preserves_a_visible_inventory(self):
        plan=[dict(source=[1,1],parts=[[2,2]]),dict(source=[2,2],skip="outside"),
              dict(source=[3,3],parts=[[4,4]])]
        q=self.audit(plan=plan)
        self.assertEqual(q["unmapped_source_lines"],[])
        self.assertEqual(q["excluded"],[dict(source=[2,2],reason="outside")])
        self.assertEqual(q["missing_header_lines"],[2])
        self.assertTrue(q["manual_review_required"])

    def test_any_part_can_be_blank_or_header_only(self):
        plan=[dict(source=[1,1],parts=[[1,1],[2,2]]),dict(source=[2,2],parts=[None])]
        q=self.audit(plan=plan)
        self.assertEqual(q["unanswered_parts"],[[1,1],[2,1]])

    def test_independent_unlabelled_sources_manual_map(self):
        q=self.audit("We identified three groups.\nData span four months.",
                     "Why three groups? When?\nOpening courtesy.",
                     [dict(source=[1,1],parts=[[1,1],[2,2]]),dict(source=[2,2],skip="context")])
        self.assertEqual(q["unanswered_parts"],[])
        self.assertFalse(q["coverage_verified"])

    def test_warn_when_whole_body_reused(self):
        q=self.audit(plan=[dict(source=[1,1],parts=[[2,2],[2,2]])])
        self.assertEqual(q["shared_reply_lines"],[2])

    def test_multirequest_signals_are_only_hints(self):
        x=self.audit(source="First? Second?\n(a) speed and (b) angle\nIf possible, why?")
        self.assertEqual(x["possible_multi_part_lines"],[1,2])
        self.assertEqual(x["unlabelled_lines"],[1,2,3])

    def test_incomplete_or_duplicate_map_fails(self):
        row=dict(source=[1,1],parts=[[2,2]])
        for plan in [[row,row],[dict(row,source=[1,3])],[dict(row,parts=[])],[dict(row,skip="outside")],
                     [dict(row,parts=[[True,2]])],[dict(source=[1,1],skip="whatever")],
                     [dict(row,source=[0,2])], [dict(row,parts=[[2,9]])],[dict(row,extra=True)]]:
            with self.subTest(plan=plan),self.assertRaises(ValueError):
                self.audit(plan=plan)

    def test_scan_all_marked_lines_not_just_claims(self):
        q=self.audit(changes="## Heading\nA ~4 h sample\nData~~, on file~~.\nA ~~s~~ **t**.\nA **bad.\n# End")
        self.assertEqual(q["inspect_markup_lines"],[2,3,5])
        self.assertFalse(q["render_verified"])

    def test_deletion_extent_separate_from_syntax(self):
        q=self.audit(changes="## Results\n~~Old Fig. 1. Flow diagram continued.~~ **Updated.**")
        self.assertEqual(q["inspect_markup_lines"], [])
        self.assertEqual(q["inspect_deletion_lines"], [2])
        self.assertIsNone(self.audit()["inspect_deletion_lines"])

    def test_read_only_cli_omits_private_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            f=[Path(folder)/(name+"privatebody.txt") for name in ("q","a","d","m")]
            for path,content in zip(f,[self.src+" privatebody",self.letter,r"Time \~3 s. ~~Old~~ **New**.",
                                        '[{"source":[1,1],"parts":[[2,2]]}]']):
                path.write_text(content,encoding="utf-8")
            job=run("review_coverage",[f[0],f[1],"--changes",f[2],"--map",f[3]])
            self.assertEqual(job.returncode,0,job.stderr)
            self.assertNotIn(b'privatebody',job.stdout+job.stderr)
            self.assertEqual(json.loads(job.stdout)["missing_header_lines"],[2])
            for args in ([f[0],f[0]],[f[0],f[1],"--map",f[2]],[f[0],f[1],"--changes",f[3].parent]):
                bad=run("review_coverage",args)
                self.assertEqual(bad.returncode,2)
                self.assertNotIn(b'privatebody',bad.stdout+bad.stderr)


    def test_review_quote_and_unrelated_pointer(self):
        q = self.audit("RC1.01\nWhich item changed?\nRC1.02\nSee above.\nRC2.02\nThank you for this helpful comment.")
        self.assertEqual(q["thin_reply_headers"], [1, 3, 5])
        self.assertEqual(q["copied_question_lines"], [2])

    def test_plain_list_and_fractional_result(self):
        q = self.audit("1) Count\nWe observed 2 samples.\n0.5 units were lost.\n3. Name\nThe title is revised.",
                       "1) Count\n2) Units\n3) Name")
        self.assertEqual(q["missing_header_lines"], [2])
        self.assertEqual(q["unknown_reply_headers"], [])

    def test_editor_then_two_reviewers(self):
        q = self.audit("Editor\nComment 1\nThe change is in Methods.\nR2-C1\nNinety days.",
                       "E.1 Scope?\nR1-C1 Please give a time.\nRC2.1 Which window?")
        self.assertEqual(q["missing_header_lines"], [2])

    def test_empty_reply_and_non_ascii_text(self):
        q = self.audit("", "审稿人 2\n意见1：解释结果。\n问题2：为何？可否复现？")
        self.assertEqual(q["possible_multi_part_lines"], [3])
        self.assertEqual(q["missing_header_lines"], [2, 3])

    def test_duplicate_body_surfaces(self):
        q = self.audit("RC1.01\nThe count is in Table 2.\nRC1.02\nThe count is in Table 2.")
        self.assertEqual(q["reused_body_lines"], [2, 4])

    def test_inline_numbers_do_not_erase_body(self):
        q = self.audit("Reviewer 1\n1. Count\n3.5 is the measured mean.\n2. Method\n2022 saw four failures.",
                       "Reviewer 1\n1. Count\n2. Method")
        self.assertFalse(q["unknown_reply_headers"])
        self.assertFalse(q["thin_reply_headers"])

    def test_map_has_locatable_pairs_and_partial_caveat(self):
        q = self.audit(plan=[dict(source=[1, 1], parts=[[2, 2]])])
        self.assertIn([3, 3], q["paired_headers"])
        self.assertIn(2, q["missing_header_lines"])
        self.assertFalse(q["coverage_verified"])

    def test_marked_header_and_pure_acknowledgement(self):
        q = self.audit("## RC1.01\nResponse: Thank you for your helpful comments.\n## RC1.02\n- [ ] TBD")
        self.assertEqual(q["thin_reply_headers"], [1,3])

    def test_text_changing_multiple_times_on_mapped_line(self):
        job = dict(reply=[1, 1], after=[1, 1, 1], present=["target"])
        q = rc.check("We added a target. We reran the comparison.", ["target"], [job])
        self.assertIn(1, q["possible_multiple_actions"])
        self.assertIn("check_other_actions", q["checks"][0]["review_reasons"])


    def test_polite_compounds_without_question_marks(self):
        source = "Explain your filter and report its effect.\n请报告日期并说明缺测原因。\nBlack and white."
        self.assertEqual(self.audit(source=source)["possible_multi_part_lines"], [1, 2])

    def test_one_action_with_auxiliaries(self):
        for action in ["We have now added a note.", "We have redrawn Fig. 2.", "We now report two groups."]:
            self.assertFalse(rc.multiple_actions(action), action)
        self.assertTrue(rc.multiple_actions("We have now added a note and removed the old panel."))


    def test_claimed_check_and_missing_location(self):
        job = dict(reply=[1, 1], after=[1, 1, 1], present=["the key"])
        audit = rc.check("We checked the key.\nWe verified the order.", ["the key"], [job])
        self.assertEqual(audit["possible_unmapped_actions"], [2])
        self.assertTrue(rc.multiple_actions("We have verified the order and relabelled the axes."))


if __name__ == "__main__":
    unittest.main()

