"""Fictional semantic and source-tracing regressions. / 用虚构反例检查语义、实答和图层依据。"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS=Path(__file__).resolve().parents[1]/"academic-response"/"scripts"
spec=importlib.util.spec_from_file_location("coverage_check", TOOLS/"review_coverage.py")
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
r=c.rc
m=r.meaning


def compare(a,b):
    result=m.compare(a,b)
    assert result["manual_review_required"] is True
    return result["cues"]


def clause(a,b,**more):
    return dict(reply=[1,1],after=[1,1,1],clause=dict(claim=a,source=b),**more)


class ScientificMeaning(unittest.TestCase):
    def test_opposite_relation_same_terms(self):
        a,b="Lab exceeded field.","Field exceeded lab."
        out=r.check(a,[b],[dict(reply=[1,1],after=[1,1,1],present=["exceeded"])])
        self.assertEqual(out["flagged_checks"],[])
        self.assertEqual(out["inspect_any"],[1])
        self.assertIn("possible_role_reversal",out["checks"][0]["meaning_review"]["cues"])

    def test_single_letters_and_negated_directions(self):
        for a,b in [("A is larger than B","B is larger than A"),
                    ("Group Z preceded group S","Group S preceded group Z"),
                    ("X predicts Y","Y predicts X")]:
            self.assertIn("possible_role_reversal",compare(a,b))
        self.assertNotIn("possible_role_reversal",compare("A was higher than B","A was greater than B"))

    def test_sequence_changed_in_place(self):
        self.assertIn("possible_role_reversal",compare("Alpha followed beta.","Alpha preceded beta."))
        self.assertIn("review_mirrored_comparison",compare("Beta followed alpha.","Alpha preceded beta."))
        self.assertNotIn("possible_role_reversal",compare("Beta followed alpha.","Alpha preceded beta."))

    def test_mirrored_phrasing_is_still_reviewed_not_rejected(self):
        a,b="The left value was higher than the right value.","The right value was lower than the left value."
        q=r.check(a,[b],[clause(a,b)])
        self.assertTrue(q["inspect_meaning"])
        self.assertFalse(q["meaning_verified"])
        self.assertFalse(q["coverage_verified"])

    def test_conditional_result_in_a_specific_sample(self):
        q=compare("Delay fell.","Delay could fall only among weekday arrivals.")
        self.assertIn("uncertainty_missing",q)
        self.assertIn("scope_missing",q)

    def test_factual_detail_dropped(self):
        for v in ("on weekdays","in summer","at 6 months","at baseline"):
            self.assertIn("check_window",compare("It might fall.","It might fall "+v+"."))

    def test_qualifier_attaches_to_different_target(self):
        for a,b in [("We reduced only K.","Only we reduced K."),
                    ("Not all roads reopened.","All roads did not reopen.")]:
            self.assertIn("check_qualifier_target",compare(a,b))

    def test_claim_attachments_swapped(self):
        a="Mean counts fell. Costs remained stable."
        b="Mean counts remained stable. Costs fell."
        self.assertIn("check_predicate_target",compare(a,b))
        self.assertNotIn("check_predicate_target",compare("Costs fell. Mean counts remained stable.",b))

    def test_same_uncertainty_wrong_part(self):
        self.assertIn("check_predicate_target",compare("X may improve. Y fell.","X improved. Y may fall."))

    def test_rearranging_two_terms_in_a_single_clause(self):
        x=m.compare("Cost was lower per attempt.","Cost per attempt was lower.")
        self.assertFalse(x["priority"])
        self.assertIn("review_word_order",x["cues"])

    def test_embedded_comparison(self):
        a="Costs were greater for new than for returning users."
        b="Costs were greater for returning than for new users."
        self.assertIn("possible_role_reversal",compare(a,b))

    def test_ordinary_rewording_separate_from_scientific_signals(self):
        a,b="Scatter could alter the ranking.","Scatter may change the ranking."
        q=r.check(a,[b],[clause(a,b)])
        self.assertTrue(q["inspect_meaning"])
        self.assertFalse(q["inspect_science_first"])

    def test_quantities_have_different_scales(self):
        for a,b in [("median","mean"),("relative change","percentage points"),
                    ("per person","per visit"),("odds","risk"),("a confidence interval","a prediction interval"),
                    ("observed count","estimated count"),("SE","SD"),("hazard","odds")]:
            with self.subTest(a=a):
                self.assertIn("check_quantity_or_measurement",compare(a,b))

    def test_no_invented_intent(self):
        self.assertIn("intent_needs_source",compare("We chose K to improve fit.","K improved fit."))

    def test_inference_does_not_become_cause(self):
        self.assertIn("cause_needs_source",compare("Noise caused delays.","Noise was associated with delays."))

    def test_negation_and_reporting_are_separate(self):
        q=compare("The group did not respond.","The response was not recorded.")
        self.assertIn("reporting_missing",q)
        self.assertIn("negation_changed",compare("We repeated it.","We did not repeat it."))

    def test_future_does_not_establish_execution(self):
        self.assertIn("planned_missing",compare("The codes were checked.","The codes will be checked."))

    def test_new_direction_even_with_hedge(self):
        q=compare("It may increase variance.","It may change variance.")
        self.assertIn("direction_needs_source",q)
        self.assertNotIn("uncertainty_missing",q)

    def test_unverified_strength(self):
        q=compare("All benchmarks improved significantly.","The first benchmark improved.")
        self.assertIn("strength_needs_source",q)
        self.assertIn("universal_needs_source",q)

    def test_numbers_signs_and_bounds(self):
        for a,b in [("r=0.9","r=−0.9"),("p<0.05","p>0.05"),("n=45","n=46"),("X≥10","X>10"),
                    ("+ 4.0","− 4.0"),("5 ms","5 s"),("25%","25"),("0.04","0.040"),
                    ("x=.2","x=.3"),("2.1E-4","2.1E-3"),("12","<12"),("A>5","A=5")]:
            with self.subTest(a=a,b=b):
                self.assertIn("check_number_unit_or_bound",compare(a,b))

    def test_condensed_quantities_need_review_not_rejection(self):
        x=m.compare("The mean fell.","The mean fell by 0.7%.")
        self.assertIn("review_omitted_quantity",x["cues"])
        self.assertNotIn("review_omitted_quantity",x["priority"])

    def test_value_assignment_changes(self):
        self.assertIn("check_value_assignment",compare("N and K were 3 and 5.","N and K were 5 and 3."))

    def test_unchanged_precision(self):
        self.assertIn("approximation_missing",compare("Delay was 17 ms.","Delay was about 17 ms."))
        for a,b in [("r=−0.2","r = -0.2"),("R≤0.3","R<=0.3"),("Fig. 4. A rose.","A rose.")]:
            self.assertNotIn("check_number_unit_or_bound",compare(a,b))

    def test_location_numbers_not_quantities(self):
        self.assertFalse(m.quantities("Fig. 2b, Table 3, Section 4.1, page 27, eq. 1."))

    def test_right_measure_wrong_subject(self):
        self.assertIn("check_new_terms",compare("Mean cost per session","Mean cost per person"))

    def test_exact_english_copy_no_extra_cue(self):
        a="The estimated sample mean may rise by 1.4% in spring."
        self.assertEqual(compare(a,a),[])
        self.assertFalse(r.check(a,[a],[clause(a,a)])["meaning_verified"])

    def test_single_clause_not_whole_neighbourhood(self):
        a,b="Delay fell.","Delay may change."
        out=r.check(a+" K may rise.",[b+" K fell."],[clause(a,b)])
        check=out["checks"][0]["meaning_review"]
        self.assertTrue(check["read_context"])
        self.assertIn("uncertainty_missing",check["clause"]["cues"])
        self.assertIn("direction_needs_source",check["clause"]["cues"])

    def test_hidden_context_still_compared(self):
        a,b="We repeated all runs.","repeated all runs."
        out=r.check(a,["We have not repeated all runs."],[clause(a,b)])
        self.assertIn("negation_changed",out["checks"][0]["meaning_review"]["cues"])

    def test_live_overrides_proposal_and_deletion(self):
        old,new,live="Raw proxy.","Mean cost.","Median cost."
        marked=f"~~{old}~~ **{new}**"
        for b in (old,new):
            with self.assertRaises(ValueError):
                r.check(new,[marked,live],[clause(new,b,marked=True,live=[2,1,1])])
        q=r.check(new,[marked,live],[clause(new,live,marked=True,live=[2,1,1])])["checks"][0]
        self.assertIn("rendered_text_differs",q["review_reasons"])
        self.assertIn("check_quantity_or_measurement",q["meaning_review"]["clause"]["cues"])

    def test_preview_only_is_explicit(self):
        q=r.check("Peak",["**Peak**"],[clause("Peak","Peak",marked=True)])
        self.assertIn("preview_only",q["checks"][0]["meaning_review"]["cues"])

    def test_repeated_or_malformed_excerpts_rejected(self):
        for sample in ["X. X.","XXX","Z"]:
            with self.assertRaises(ValueError):
                r.check("X",[sample],[clause("X","X")])
        for invalid in (None,[],{},dict(claim="X",source="Y",why="Z"),dict(claim=123,source="Y")):
            with self.assertRaises(ValueError):
                r.check("X",["Y"],[dict(reply=[1,1],after=[1,1,1],clause=invalid)])

    def test_no_partial_numbers(self):
        for case in ["−5","0.5","5.0","5%","5x","<5"]:
            with self.assertRaises(ValueError):
                r.check("5",[case],[clause("5","5")])

    def test_two_destinations_different_facts(self):
        a,b="The sample mean fell.","The projected mean might rise."
        job=clause(a,a)
        out=r.check(a,[a,b],[job,dict(clause(a,b),after=[2,1,1])])
        self.assertEqual(out["inspect_meaning"],[2])

    def test_position_only_cli(self):
        secret="PrivateLabel"
        with tempfile.TemporaryDirectory() as folder:
            paths=[Path(folder)/(secret+v+".txt") for v in ("a","b")]
            a,b=secret+" increased.",secret+" may change."
            for file,text in zip(paths,[a,b]):
                file.write_text(text,encoding="utf-8")
            for data,code in [([clause(a,b)],0),([clause(a,a)],2)]:
                proc=subprocess.run([sys.executable,"-I","-B",str(TOOLS/"reply_check.py"),*map(str,paths)],
                                    input=json.dumps(data),text=True,capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,code)
                self.assertNotIn(secret,proc.stdout+proc.stderr)
                if not code:
                    self.assertEqual(json.loads(proc.stdout)["inspect_meaning"],[1])


class Artwork(unittest.TestCase):
    def setUp(self):
        self.text="The symbols in Fig. 3 represent the study regions."
        self.data=[self.text, "Map key for regions.\nThe layer belongs in this map.\nUnrelated notes."]
        self.a=dict(at=[2,1,1],basis="record")
        self.b=dict(at=[2,2,2],basis="confirmation")
        self.item=dict(edit="assign",identity=self.a,inclusion=self.b)

    def check(self,**changes):
        return r.check(self.text,self.data,[clause(self.text,self.text,layer=dict(self.item,**changes))])

    def test_new_key_is_not_evidence(self):
        q=self.check(identity=dict(at=[1,1,1],basis="record"))
        self.assertEqual(q["hold_figure_changes"],[1])
        self.assertIn("identity_points_to_edit",q["checks"][0]["layer_review"]["cues"])

    def test_tentative_letter_and_definitive_label(self):
        a="The symbols in Fig. 3 may represent the study regions."
        q=r.check(a,self.data,[clause(a,self.text,layer=self.item)])
        self.assertIn("check_definitive_label",q["checks"][0]["meaning_review"]["cues"])
        self.assertEqual(q["hold_figure_changes"],[1])

    def test_identity_and_inclusion_separate(self):
        for patch in (dict(identity=None),dict(inclusion=None),dict(identity=None,inclusion=None)):
            q=self.check(**patch)
            self.assertEqual(q["hold_figure_changes"],[1])

    def test_removal_also_needs_support(self):
        self.assertEqual(self.check(edit="remove",inclusion=None)["hold_figure_changes"],[1])

    def test_inferences_and_conflicts(self):
        for code in ["inference","conflict"]:
            self.assertEqual(self.check(identity=dict(self.a,basis=code))["hold_figure_changes"],[1])

    def test_assumed_provenance_checked(self):
        for value in ["Similar panel uses regions.","The layer may be regional.","图层归属待核。","It is not a region."]:
            self.data[1]=value+"\nHere."
            self.assertEqual(self.check()["hold_figure_changes"],[1])

    def test_record_alone_never_approves(self):
        q=self.check()
        x=q["checks"][0]["layer_review"]
        self.assertFalse(x["support_verified"])
        self.assertTrue(x["manual_review_required"])
        self.assertEqual(q["check_figure_sources"],[1])
        self.assertEqual(x["evidence"]["inclusion"],[2,2,2])
        self.assertEqual(q["hold_figure_changes"],[])

    def test_unresolved_label_does_not_block_independent_display_edit(self):
        for action in ["display","preserve"]:
            q=self.check(edit=action,identity=None)
            self.assertEqual(q["hold_figure_changes"],[])
            self.assertIn("identity_open",q["checks"][0]["layer_review"]["cues"])

    def test_missing_trace_surfaced_by_default(self):
        q=r.check(self.text,self.data,[clause(self.text,self.text)])
        self.assertEqual(q["check_figure_sources"],[1])
        self.assertIn("no_layer_record",q["checks"][0]["meaning_review"]["cues"])

    def test_bad_sources_rejected(self):
        for item in [dict(self.a,at=[5,1,2]),dict(self.a,basis="sure"),{},["x"],True,
                     dict(self.a,at=[2,0,1]),dict(self.a,at=[True,1,1]),dict(self.a,note="free")]:
            with self.assertRaises(ValueError):
                self.check(identity=item)

    def test_overlap_on_several_lines(self):
        self.data.append("Text.\nText.\nText.")
        item=dict(self.item,inclusion=dict(self.b,at=[3,1,2]))
        q=r.check(self.text,self.data,[dict(reply=[1,1],after=[3,2,3],present=["Text"],layer=item)])
        self.assertEqual(q["hold_figure_changes"],[1])


class DirectAnswers(unittest.TestCase):
    def audit(self,answer,body=None,need="purpose",source="RC1.1 Explain the purpose of tariff.",parts=None):
        if parts is None:
            parts=[dict(need=need,reply=[2,2],answer=answer)]
        text=answer if body is None else body
        return c.audit(source,"RC1.1\n"+text,[dict(source=[1,1],parts=parts)])

    def test_topic_name_is_not_its_role(self):
        out=self.audit("Tariff","Tariff, temperature and price. Please see Table 4.")
        self.assertIn("check_answer_to_request",out["answer_checks"][0]["cues"])
        self.assertFalse(out["coverage_verified"])

    def test_concrete_function(self):
        out=self.audit("It represents scheduled demand.")
        self.assertEqual(out["unanswered_parts"],[])
        self.assertEqual(out["inspect_answers"],[])
        self.assertFalse(out["meaning_verified"])

    def test_absent_quote_cannot_come_from_revision(self):
        out=self.audit("It represents annual capacity.","We added this clarification.")
        self.assertEqual(out["unanswered_parts"],[[1,1]])
        self.assertIn("missing_answer_clause",out["answer_checks"][0]["cues"])
        self.assertEqual(out["check_edit_notice_lines"],[2])

    def test_null_part_and_deleted_reply(self):
        for quote in [None,"Old answer"]:
            out=self.audit(quote,"~~Old answer~~ **Only a heading remains.**")
            self.assertEqual(out["unanswered_parts"],[[1,1]])

    def test_cannot_extract_an_answer_from_ambiguous_markup(self):
        q=self.audit("It represents time.","~~It represents time.")
        self.assertTrue(q["unanswered_parts"])
        q=self.audit("It represents time.","~~It represents heat.~~ **It represents time.**")
        self.assertFalse(q["unanswered_parts"])

    def test_same_text_different_targets_remain_separate(self):
        text="It represents scheduled demand."
        parts=[dict(need=v,reply=[2,2],answer=text) for v in ("purpose","reason")]
        out=self.audit(text,parts=parts)
        self.assertEqual(out["shared_answer_parts"],[[[1,1],[1,2]]])
        self.assertEqual(out["inspect_answers"],[[1,2]])

    def test_ambiguity(self):
        x="It represents scheduled demand."
        for body,interval in [(x+" "+x,[2,2]),(x+"\n"+x,[2,3])]:
            out=self.audit(x,body,parts=[dict(need="purpose",reply=interval,answer=x)])
            self.assertEqual(out["unanswered_parts"],[[1,1]])
            self.assertEqual(out["answer_checks"][0]["cues"],["ambiguous_answer_clause"])

    def test_two_direct_answers_on_one_line(self):
        a,b="It represents annual use.","We used it because monthly records were missing."
        parts=[dict(need=t,reply=[2,2],answer=s) for t,s in [("purpose",a),("reason",b)]]
        out=self.audit(a,a+" "+b,parts=parts)
        self.assertEqual(out["shared_reply_lines"],[2])
        self.assertFalse(out["shared_answer_parts"])
        self.assertEqual(out["unanswered_parts"],[])

    def test_unknown_is_a_reviewable_answer(self):
        q=self.audit("The intended weighting is unknown, so we cannot infer the aggregate risk.")
        self.assertIn("verify_gap_and_consequence",q["answer_checks"][0]["cues"])
        self.assertEqual(q["unanswered_parts"],[])

    def test_independent_gap_under_wrong_speaker(self):
        x="It represents scheduled demand."
        out=self.audit(x,source="RC2.1 State the purpose.")
        self.assertEqual(out["other_point"],[[1,1]])

    def test_note_cannot_answer(self):
        for note in ["Author note:","Note to the author:","给作者的说明：","Internal notes:"]:
            x="It represents annual capacity."
            self.assertTrue(self.audit(x,note+" "+x)["unanswered_parts"])

    def test_invalid_input_not_a_silent_pass(self):
        row=dict(need="reason",reply=[2,2],answer="None")
        for patch in [dict(need="fiction"),dict(answer=["X"]),dict(answer=""),dict(answer="**note**"),
                      dict(need=1),dict(reply=[True,2]),dict(extra=1)]:
            with self.assertRaises(ValueError):
                self.audit("None",parts=[dict(row,**patch)])

    def test_possible_lists_without_two_question_marks(self):
        for text in ["State the reason and remaining limitations.","Why did you choose A and how was it scored",
                     "Unclear why. Please identify the source.","Give an interval as well as point estimates.",
                     "Define revenue. Describe fees.","请说明原因和后果。","报告均值、区间，并注明样本数。"]:
            out=self.audit("We added costs.",source="RC1.1 "+text)
            self.assertEqual(out["inspect_unsplit_source"],[1],text)

    def test_no_automatic_splitting_of_an_alternative(self):
        text="Please use a circle or a square."
        out=self.audit("We added it.",source=text)
        self.assertEqual(out["declared_parts"],1)
        self.assertFalse(out["coverage_verified"])

    def test_repeated_source_headers_and_skipped_lists(self):
        out=c.audit("RC2.1 State the reason and outcome.\nRC2.1 Time?","",
                    [dict(source=[1,1],skip="context"),dict(source=[2,2],parts=[None])])
        self.assertEqual(out["repeated_source_headers"],[1,2])
        self.assertEqual(out["inspect_unsplit_source"],[1])

    def test_quote_is_not_exposed(self):
        label="PrivateAliasZ"
        out=self.audit(label,"It represents "+label+".")
        self.assertNotIn(label,json.dumps(out))

    def test_chinese_role(self):
        x="它表示该层的有效厚度。"
        out=self.audit(x,source="RC1.1 说明参数的含义。")
        self.assertNotIn("check_answer_to_request",out["answer_checks"][0]["cues"])

    def test_legacy_ranges_are_still_marked(self):
        out=self.audit("A reason.",parts=[[2,2]])
        self.assertEqual(out["range_only_parts"],1)
        self.assertFalse(out["coverage_verified"])


if __name__=="__main__":
    unittest.main()

