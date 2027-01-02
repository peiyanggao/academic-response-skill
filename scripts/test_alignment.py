"""Fictional checks for exact destinations, substantive answers and panel records.
独立构造的虚拟对照，核对位置、子问和分图来源。不会读取稿件或联网。
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS=Path(__file__).resolve().parents[1]/"academic-response"/"scripts"
spec=importlib.util.spec_from_file_location("coverage_check",TOOLS/"review_coverage.py")
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
r=c.rc
m=r.meaning
marks=r.marks


def job(a,b,at=1,**kw):
    return dict(reply=[1,1],after=[1,at,at],clause=dict(claim=a,source=b),**kw)


def link(a,b,claim=None,source=None,**kw):
    out=r.check(a,[b],[job(claim or a,source or b,**kw)])
    assert not out["meaning_verified"] and out["manual_review_required"]
    return out["checks"][0]["claim_link"]


class DeliveredValues(unittest.TestCase):
    def test_number_located_in_another_section(self):
        a="Methods reports 72 readings."
        b="Methods specifies the instrument."
        q=r.check(a,[b+"\nResults reports 72 readings."],[job(a,b)])
        self.assertIn("confirm_value_at_named_site",q["checks"][0]["claim_link"]["cues"])
        self.assertEqual(q["inspect_scope_first"],[1])

    def test_matching_number_and_locator(self):
        for loc in ("Table 7", "Figure 3a", "Section 4.1", "§4.1"):
            a=loc+" gives 29 readings."
            self.assertNotIn("confirm_value_at_named_site",link(a,"There were 29 readings.")["cues"])

    def test_total_can_be_computed_but_is_not_shown(self):
        a="The proof shows the total of 18."
        self.assertIn("confirm_value_at_named_site",link(a,"Day one 8, day two 10.")["cues"])
        self.assertNotIn("confirm_value_at_named_site",link("Adding 8 and 10 yields 18.",
                                                            "Day one 8, day two 10.")["cues"])

    def test_each_named_section_requires_its_own_values(self):
        a="The Abstract and Discussion now give these estimates."
        b="Delay was 45 minutes."
        q=r.check(a,[b+"\n"+b],[job(a,b,site="Abstract"),job(a,b,2,site="Discussion")])
        self.assertEqual(q["inspect_scope_first"],[1,2])
        for z in q["checks"]:
            self.assertIn("resolve_referenced_items",z["claim_link"]["cues"])

    def test_examine_explicit_units_of_rankings(self):
        b="North had the most distinct visitors."
        self.assertIn("confirm_ranking_unit",link("North had the most visits.",b)["cues"])
        self.assertNotIn("confirm_ranking_unit",link(b,b)["cues"])
        self.assertNotIn("confirm_ranking_unit",link("The site was open.",b)["cues"])


class EvidenceBasis(unittest.TestCase):
    def test_matching_numbers_do_not_identify_method(self):
        b="Dividing by the available trips reproduces the reported percentage."
        a="The rate was defined as delays per available trip."
        q=r.check(a,[b],[job(a,b)])
        self.assertEqual(q["inspect_scope_first"],[1])
        self.assertIn("verify_original_definition",q["checks"][0]["claim_link"]["cues"])

    def test_reconstruction_can_be_labelled_as_such(self):
        b="The original amount can be recovered from the passenger totals."
        for a in (b,"The total matches the rounded value.","We propose a rate per trip.",
                  "We cannot tell whether the rate was calculated using all trips."):
            self.assertNotIn("verify_original_definition",link(a,b)["cues"])

    def test_explicit_definition(self):
        s="Load was defined as packages per vehicle."
        self.assertNotIn("verify_original_definition",link("Load denotes packages per vehicle.",s)["cues"])

    def test_recorded_zero_is_local(self):
        for b in ["The register lists zero returns.","Missing visits were coded as 0.",
                  "There were zero recorded exits."]:
            self.assertIn("recorded_zero_vs_absence",link("There were no exits.",b)["cues"])

    def test_reporting_a_zero(self):
        b="The register recorded zero arrivals."
        for a in ["There were zero recorded arrivals.","There were no arrivals observed.",
                  "The register recorded zero arrivals.","There may have been no arrivals."]:
            self.assertNotIn("recorded_zero_vs_absence",link(a,b)["cues"])

    def test_measured_zero_retains_context(self):
        a="The container had no defects."
        self.assertNotIn("recorded_zero_vs_absence",link(a,"The sealed container was free of defects.")["cues"])

    def test_aim_does_not_establish_benefit(self):
        b="The layout was designed to reduce walking time."
        a="The layout reduced walking time."
        q=r.check(a,[b],[job(a,b)])
        self.assertIn("verify_effect_beyond_aim",q["checks"][0]["claim_link"]["cues"])
        self.assertEqual(q["inspect_scope_first"],[1])

    def test_effect_is_qualified_or_directly_reported(self):
        a="The layout reduced walking time."
        b="We chose this layout in order to reduce walking time."
        for claim,source in [(b,b),("The layout could have reduced walking time.",b),
                             (a,"The layout reduced walking time by one minute.")]:
            self.assertNotIn("verify_effect_beyond_aim",link(claim,source)["cues"])


class LocalClaim(unittest.TestCase):
    def test_qualifier_outside_selection(self):
        for b in ["Only in winter, delay fell.", "Possibly delay fell.", "Without filtering, delay fell.",
                  "If open, delay fell.", "The records do not show that delay fell."]:
            self.assertIn("read_omitted_condition",link("Delay fell.",b,source="delay fell.")["cues"])

    def test_right_side_condition(self):
        q=link("Delay fell.","Delay fell, but only at night.",source="Delay fell")
        self.assertIn("read_omitted_condition",q["cues"])

    def test_clipped_admission_in_reply(self):
        q=link("We cannot confirm that delay fell.","delay fell.",claim="delay fell.")
        self.assertIn("read_omitted_condition",q["cues"])

    def test_unrelated_uncertain_sentences(self):
        q=r.check("Cost fell.",["Timing may vary. Cost fell. This was unverified."],[job("Cost fell.","Cost fell.")])
        self.assertTrue(q["inspect_science_first"])
        self.assertEqual(q["inspect_claim_links"],[])

    def test_no_sentence_pooling(self):
        a="Cost fell. Counts increased."
        b="Cost increased. Counts fell."
        self.assertIn("select_one_statement",link(a,b)["mapping"])
        self.assertIn("direction_needs_source",link(a,b,"Cost fell.","Cost increased.")["cues"])

    def test_reason_versus_description(self):
        for a in ["We explain why hours vary.","We justified the interval.","The new paragraph states the reason."]:
            self.assertIn("reason_not_shown_here",link(a,"Opening hours vary.")["cues"])
        self.assertNotIn("reason_not_shown_here",link(a,"Hours vary because daily bookings differ.")["cues"])

    def test_hidden_verb(self):
        q=link("Section 8 explains why roads closed.","Roads closed.",claim="roads closed.")
        self.assertIn("reason_not_shown_here",q["cues"])

    def test_operation_separate_from_output(self):
        q=link("We recalculated cost.","Cost was 5.")
        self.assertIn("operation_needs_record",q["cues"])
        self.assertNotIn("operation_needs_record",link("We recalculated cost.","Cost was recalculated.")["cues"])

    def test_declarative_prior(self):
        self.assertIn("need_prior_or_confirmation",link("We added cost.","Cost fell.")["mapping"])
        out=r.check("We added cost.",["Cost fell.","Omitted."],[job("We added cost.","Cost fell.",before=[2,1,1])])
        self.assertEqual(out["inspect_site_map"],[])

    def test_test_attribution(self):
        a="Damage increased from 2% to 5% (p = 0.03)."
        b="Damage increased from 2% to 5%. The load test gave p = 0.03."
        self.assertIn("identify_tested_outcome",link(a,b)["cues"])
        self.assertNotIn("identify_tested_outcome",link(a,a)["cues"])

    def test_hypothesis_not_in_file(self):
        a="The trend was statistically significant."
        self.assertIn("identify_tested_outcome",link(a,"The trend was positive.")["cues"])

    def test_group_swapped(self):
        a="A recorded 11 ms and B recorded 14 ms."
        b="B had 11 ms whereas A had 14 ms."
        self.assertIn("check_value_owner",link(a,b)["cues"])
        self.assertNotIn("check_value_owner",link(a,"B had 14 ms whereas A had 11 ms.")["cues"])

    def test_different_normalization(self):
        for a,b in [("per record","per trial"),("adjusted","crude"),("standardised","unstandardized"),
                    ("difference in dose","ratio of doses")]:
            self.assertIn("check_quantity_or_measurement",link(a,b)["cues"])

    def test_tiling_shortcuts_and_bounds(self):
        for s in ("< 5", "± 5", "- 5","5 ms","5 %"):
            self.assertIn("read_omitted_condition",link("5",s,source="5")["cues"])
        self.assertFalse(link("5 ms","5 ms")["cues"])

    def test_skip_line_numbers_but_keep_p_values(self):
        self.assertFalse(m.quantities("Lines 17–19 and pp. 12–14."))
        self.assertTrue(m.quantities("p < 0.003"))
        self.assertTrue(m.quantities("p = 0.003"))

    def test_subject_must_occur_in_selected_clause(self):
        a="Costs fell."
        b="Costs were unknown. Visits fell."
        q=link(a,b,source="Visits fell.",subject="Costs")
        self.assertIn("subject_not_in_current_clause",q["cues"])
        with self.assertRaises(ValueError):
            link(a,b,subject="Visits")

    def test_phrase_repetition_and_invalid_targets(self):
        for v in [None,""," ","%",123,True,["Hours"],"our","hours"]:
            with self.assertRaises(ValueError):
                link("Hours vary.","Hours vary.",subject=v)

    def test_locator_is_not_decimal(self):
        self.assertEqual(len(m.split_statements("In Fig. 2, F was 2.3. G fell.")),2)
        self.assertEqual(len(m.split_statements("See Eq. 3. Data show p = .03.")),2)

    def test_explain_narrow_claim(self):
        q=link("The caption lists rates.","The caption lists rates.")
        self.assertFalse(q["cues"])
        self.assertFalse(q["mapping"])


    def test_not_detected_not_absent(self):
        claim="The control had no effect."
        for line in ["The control had no detectable effect.","We found no evidence of an effect.",
                     "The effect was non-significant.","The effect was undetectable."]:
            self.assertIn("absence_vs_nondetection",link(claim,line)["cues"])
            self.assertNotIn("absence_vs_nondetection",link(line,line)["cues"])

    def test_cause_reversed(self):
        x="The door jammed because the lock bent."
        y="The lock bent because the door jammed."
        self.assertIn("possible_role_reversal",link(x,y)["cues"])
        self.assertNotIn("possible_role_reversal",link(x,x)["cues"])

    def test_rejection_before_a_quote(self):
        a="Valve life declined."
        self.assertIn("read_omitted_condition",link(a,"It is incorrect that "+a,source=a)["cues"])

    def test_rejected_slicing_of_apparent_confirmation(self):
        q=c.audit("R1.2 Was the test repeated?","R1.2\nWe cannot confirm that the test was repeated.",
                  [dict(source=[1,1],parts=[dict(need="status",reply=[2,2],answer="the test was repeated.")])])
        self.assertIn("read_answer_qualifier",q["answer_checks"][0]["substance"])

    def test_partly_overlapping_file_versions(self):
        a="We added cost."
        out=r.check(a,["Old.\nCost."],[dict(job(a,"Cost."),before=[1,1,1],after=[1,1,2])])
        self.assertIn("overlapping_versions",out["checks"][0]["claim_link"]["mapping"])


class Locations(unittest.TestCase):
    a="Section 2 and Section 4 now state that demand fell."
    phrase="demand fell."
    good="Section 2. The records show demand fell."
    bad="Section 4. We could not determine demand."

    def test_two_destinations(self):
        items=[job(self.phrase,self.phrase,site="Section 2"),
               job(self.phrase,"We could not determine demand.",2,site="Section 4")]
        out=r.check(self.a,[self.good+"\n"+self.bad],items)
        self.assertEqual(out["inspect_claim_links"],[2])
        for entry in out["checks"]:
            self.assertNotIn("check_unmapped_sites",entry["claim_link"]["mapping"])

    def test_second_missing(self):
        q=link(self.a,self.good,self.phrase,self.phrase,site="Section 2")
        self.assertIn("check_unmapped_sites",q["mapping"])

    def test_cross_destination_evidence(self):
        shared="Section 2 and Section 4. The records show demand fell."
        items=[job(self.phrase,self.phrase,site=s) for s in ["Section 2","Section 4"]]
        q=r.check(self.a,[shared],items)
        self.assertEqual(q["inspect_site_map"],[1,2])
        for row in q["checks"]:
            self.assertIn("shared_site_evidence",row["claim_link"]["mapping"])

    def test_shared_evidence_not_cured_by_different_terms(self):
        items=[job(self.phrase,self.phrase,site="Section 2"),job(self.phrase,"records",site="Section 4")]
        q=r.check(self.a,[self.good],items)
        self.assertIn("shared_site_evidence",q["checks"][1]["claim_link"]["mapping"])
        self.assertIn(2,q["inspect_claim_links"])

    def test_duplicate_label(self):
        row=job(self.phrase,self.phrase,site="Section 2")
        q=r.check(self.a,[self.good],[row,row])
        self.assertIn("duplicate_site",q["checks"][0]["claim_link"]["mapping"])

    def test_cannot_transfer_link_to_next_sentence(self):
        q=link("Section 2 is unchanged. We report demand fell.",self.good,self.phrase,self.phrase,site="Section 2")
        self.assertIn("site_outside_claim_sentence",q["mapping"])

    def test_suggested_location_does_not_match(self):
        with self.assertRaises(ValueError):
            link(self.a,self.good,self.phrase,self.phrase,site="Section 3")

    def test_plural_sites(self):
        for s in ["the abstract and conclusions","Figs. 2–4","Fig. 2a,b","Section 1 and 2",
                  "the Results section and Discussion","Panel B and C","throughout"]:
            self.assertTrue(m.plural_sites(s),s)
        for s in ["Fig. 2 caption","The caption of Figure 4A","one panel","Section 2.3"]:
            self.assertFalse(m.plural_sites(s),s)

    def test_parenthetical_panel_and_caption_are_separate(self):
        self.assertEqual(m.sites("Panel (a)"),m.sites("Panel A"))
        self.assertTrue(m.plural_sites("Figure 3 and its caption"))
        self.assertFalse(m.plural_sites("caption of Figure 3"))

    def test_no_borrowing(self):
        q=link("On the axis, we added units.","The caption mentions units.")
        self.assertIn("caption_is_not_panel",q["cues"])

    def test_invalid_mapping(self):
        with self.assertRaises(ValueError):
            r.check("Data.",["Data."],[dict(reply=[1,1],after=[1,1,1],site="Data",present=["Data"])])

    def test_structural_map_only(self):
        q=link("Sections 1 and 3 give limits.","Both limits are listed.")
        self.assertIn("destination_not_mapped",q["mapping"])
        self.assertTrue(q["manual_review_required"])


class ExactAnswer(unittest.TestCase):
    def audit(self,need,answer,question="Why choose 7?",target=None,ask=...):
        item=dict(reply=[2,2],answer=answer,need=need,ask=question if ask is ... else ask)
        if target is not None:
            item["target"]=target
        out=c.audit("R1.5 "+question,"R1.5\n"+(answer or "Unclear."),[dict(source=[1,1],parts=[item])])
        self.assertFalse(out["coverage_verified"])
        self.assertFalse(out["meaning_verified"])
        return out

    def signals(self,*args,**kw):
        return self.audit(*args,**kw)["answer_checks"][0]["substance"]

    def test_explanation_without_reason(self):
        for line in ["We have clarified this in Section 3.","Section 2 now explains the reason.",
                     "We added the rationale in the Results section."]:
            self.assertIn("supply_rationale",self.signals("reason",line))
        self.assertFalse(self.signals("reason","We chose 7 because every run lasted 7 days."))

    def test_reason_clause_only(self):
        self.assertFalse(self.signals("reason","We added staggered starts to avoid congestion."))

    def test_direct_answer_without_notice(self):
        x="We now explain that rates vary because prices changed."
        self.assertEqual(self.audit("reason",x)["inspect_substance_first"],[])

    def test_location_asks_can_be_answered_by_location(self):
        self.assertFalse(self.signals("location","We added the rule to Section 3.","Where is the rule?"))
        self.assertIn("locate_finding",self.signals("result","We reported the result in Section 3."))

    def test_both_sides(self):
        self.assertIn("check_both_sides",self.signals("comparison","Usage was higher."))
        for text in ["Usage was higher than planned.","Mean counts were 2 and 6, respectively.",
                     "Each desk served 8 users versus 11 previously."]:
            self.assertFalse(self.signals("comparison",text))

    def test_variable_names_only(self):
        self.assertIn("supply_role",self.signals("purpose","List length and waiting time."))
        self.assertFalse(self.signals("purpose","List length measures unmet demand."))

    def test_variable_attachment(self):
        q="State the role of age and tenure."
        a="We added tenure. Age represents time since installation."
        x=self.audit("purpose",a,q,"tenure")
        self.assertEqual(x["inspect_substance_first"],[[1,1]])
        self.assertIn("check_which_object",x["answer_checks"][0]["substance"])
        self.assertIn("locate_requested_object",self.signals("purpose","Age represents use.",q,"tenure"))

    def test_counterfactual_explains_reason(self):
        self.assertFalse(self.signals("reason","Without the label, a reader might confuse the two traces."))
        self.assertFalse(self.signals("comparison","Bus fares were twice as high as tram fares."))

    def test_empty_language_about_method(self):
        for text in ["We gave further details in the text.","This is now clearly described.","It is already specified."]:
            self.assertIn("give_procedure",self.signals("method",text))

    def test_gap_has_specific_impact(self):
        x="The raw counts are missing."
        self.assertIn("what_cannot_be_concluded",self.signals("result",x))
        self.assertFalse(self.signals("result",x+" Without them we cannot estimate the rate."))

    def test_gap_has_record(self):
        x="Status is unknown. We cannot compare the periods."
        self.assertIn("identify_decisive_record",self.signals("status",x))
        self.assertFalse(self.signals("status",x+" We would need the run log."))

    def test_gap_chinese(self):
        self.assertFalse(self.signals("result","尚未提供次数记录，无法判断两组的差异。"))
        self.assertIn("what_cannot_be_concluded",self.signals("method","原始记录缺少分组信息。"))

    def test_scope_limit_is_itself_consequence(self):
        self.assertFalse(self.signals("consequence","Therefore we cannot infer the direction."))
        self.assertIn("explain_impact",self.signals("consequence","We have revised Section 2."))

    def test_named_edit_is_inadequate_for_method(self):
        self.assertIn("give_procedure",self.signals("method","We included the details in Methods."))
        self.assertFalse(self.signals("method","We counted one order per account."))

    def test_ask_must_be_from_actual_source(self):
        for q in ["","choose 6", "hoose",["Why"],None,True]:
            with self.assertRaises(ValueError):
                self.signals("reason","It was cheaper.",ask=q)
        with self.assertRaises(ValueError):
            self.signals("reason","It was cheaper.",target="price")
        with self.assertRaises(ValueError):
            self.signals("reason","It was cheaper.",question="Why? Why?",ask="Why?")

    def test_null_answer(self):
        q=self.audit("comparison",None)
        self.assertEqual(q["unanswered_parts"],[[1,1]])
        self.assertEqual(q["inspect_substance_first"],[[1,1]])

    def test_author_acknowledgment(self):
        self.assertIn("request_instead_of_answer",self.signals("reason","You requested the reason."))

    def test_range_only_not_proof(self):
        out=c.audit("R1.1 Explain x.","R1.1\nWe made changes.",[dict(source=[1,1],parts=[[2,2]])])
        self.assertEqual(out["parts_without_ask"],[[1,1]])
        self.assertEqual(out["range_only_parts"],1)
        self.assertFalse(out["coverage_verified"])

    def test_no_text_leak(self):
        term="SecretTerm"
        q=self.audit("result","We reported "+term+".","Report "+term+".",target=term)
        self.assertNotIn(term,json.dumps(q))

    def test_shared_ask_inspected(self):
        item=dict(need="result",ask="Give both",reply=[2,2],answer="It was 1.")
        q=c.audit("R1.5 Give both.","R1.5\nIt was 1.",[dict(source=[1,1],parts=[item,item])])
        self.assertEqual(q["shared_requests"],[[[1,1],[1,2]]])
        self.assertEqual(q["shared_answer_parts"],[[[1,1],[1,2]]])


class Figures(unittest.TestCase):
    text="Panel C uses rings for cities."
    note="Panel C includes rings in this version."

    def run_check(self,a,b,letter=None,**more):
        layer=dict(edit="assign",panel="Panel C",mark="rings",identity=dict(at=[2,1,1],basis="record"),
                   inclusion=dict(at=[2,2,2],basis="confirmation"))
        layer.update(more)
        return r.check(letter or self.text,[self.text,a+"\n"+b],[job(letter or self.text,self.text,layer=layer)])

    def test_two_records_and_export(self):
        q=self.run_check("Panel C. Rings indicate cities.",self.note)
        self.assertFalse(q["hold_figure_changes"])
        self.assertFalse(q["checks"][0]["layer_review"]["support_verified"])
        self.assertNotIn("cities",json.dumps(q))

    def test_other_panel(self):
        q=self.run_check("Panel B uses rings for cities.",self.note)
        self.assertEqual(q["hold_figure_changes"],[1])
        self.assertIn("identity_different_panel",q["checks"][0]["layer_review"]["cues"])

    def test_numbered_parenthesis(self):
        self.assertEqual(m.sites("Fig. 12(B)"),m.sites("Figure 12b"))
        self.assertNotEqual(m.sites("Fig. S3(a)"),m.sites("Figure 3A"))

    def test_other_mark(self):
        q=self.run_check("Panel C shows strings.",self.note)
        self.assertIn("identity_mark_unspecified",q["checks"][0]["layer_review"]["cues"])

    def test_same_mark_but_wrong_display(self):
        q=self.run_check(self.text,self.note,letter="Panel D uses rings for cities.")
        self.assertTrue(q["hold_figure_changes"])

    def test_same_mark_but_no_inclusion(self):
        q=self.run_check(self.text,"We approve Panel C.")
        self.assertIn("inclusion_mark_unspecified",q["checks"][0]["layer_review"]["cues"])

    def test_conflicting_panels(self):
        q=self.run_check("Panel C and Panel D both use rings.",self.note)
        self.assertTrue(q["hold_figure_changes"])

    def test_preserve_is_not_reassignment(self):
        q=self.run_check("Other panels use rings.",self.note,edit="preserve")
        self.assertFalse(q["hold_figure_changes"])
        self.assertTrue(q["checks"][0]["layer_review"]["cues"])

    def test_unusable_panel_names(self):
        for bad in (None,True,5,"","my chart","Fig. 4 and Fig. 5"):
            with self.assertRaises(ValueError):
                self.run_check(self.text,self.note,panel=bad)


class FinalReading(unittest.TestCase):
    def test_protect_raw_comparators(self):
        old="Range X<9 except Y>6."
        new="Range X<8 except Y>7."
        marked=marks.render(old,new)
        self.assertIn(r"\<",marked)
        self.assertIn(r"\>",marked)
        self.assertEqual(r.project(marked),(old,new))
        self.assertFalse(marks.scan(marked))

    def test_raw_span_risk(self):
        s="~~X<8~~ **X>8**."
        self.assertEqual(marks.scan(s),[1])
        with self.assertRaises(ValueError):
            r.project(s)

    def test_rendered_comparators(self):
        q=marks.inspect_pair(dict(old="X<8.",new="X>8.",marked=r"~~X\<8~~ **X\>8**.",
                                  html="<p><del>X&lt;8</del> <strong>X&gt;8</strong>.</p>"))
        self.assertEqual(q["findings"],[])

    def test_comparator_and_approximation_survive(self):
        old="For ~8 points, X < 10."
        new="For ~7 points, X > 10."
        self.assertEqual(r.project(marks.render(old,new)),(old,new))

    def test_checked_live_version_has_priority(self):
        q=r.check("The gap fell.",["The gap ~~rose~~ **fell**.","The gap rose."],
                  [job("The gap fell.","The gap rose.",marked=True,live=[2,1,1])])
        self.assertIn("rendering_disagrees",q["checks"][0]["claim_link"]["cues"])
        self.assertEqual(q["inspect_claim_links"],[1])

    def test_private_command(self):
        with tempfile.TemporaryDirectory() as folder:
            s=Path(folder)/"source.txt"
            t=Path(folder)/"letter.txt"
            p=Path(folder)/"part.json"
            s.write_text("R1.1 What does NonPublicTerm mean?",encoding="utf-8")
            t.write_text("R1.1\nWe added NonPublicTerm.",encoding="utf-8")
            row=dict(need="definition",reply=[2,2],answer="We added NonPublicTerm.",
                     ask="What does NonPublicTerm mean?",target="NonPublicTerm")
            for ask,code in [(row,0),(dict(row,target="NonPublicTermTwo"),2)]:
                p.write_text(json.dumps([dict(source=[1,1],parts=[ask])]),encoding="utf-8")
                proc=subprocess.run([sys.executable,"-I","-B",str(TOOLS/"review_coverage.py"),str(s),str(t),
                                     "--map",str(p)],capture_output=True,text=True,timeout=10)
                self.assertEqual(proc.returncode,code)
                self.assertNotIn("NonPublic",proc.stdout+proc.stderr)
                if not code:
                    self.assertEqual(json.loads(proc.stdout)["inspect_substance_first"],[[1,1]])


class ScientificScope(unittest.TestCase):
    def risks(self,claim,text,original=None,**kw):
        docs=[text]
        if original is not None:
            docs.append(original)
            kw["before"]=[2,1,1]
        audit=r.check(claim,docs,[job(claim,text,**kw)])
        self.assertNotIn("ArchiveTerm",json.dumps(audit))
        self.assertFalse(audit["meaning_verified"])
        return audit["checks"][0]["claim_link"]["cues"]

    def test_limitation_follows_object(self):
        text="Group A was observed. Group B was estimated."
        self.assertIn("check_object_fact_pair",self.risks("Group B was observed.",text))
        self.assertNotIn("check_object_fact_pair",self.risks("Group A was observed.",text))

    def test_reordered_entities(self):
        text="Q11 rose by 7% whereas Q14 fell by 7%."
        self.assertIn("check_object_fact_pair",self.risks("Q14 rose by 7% whereas Q11 fell by 7%.",text))
        self.assertNotIn("check_object_fact_pair",self.risks("Q14 fell by 7% whereas Q11 rose by 7%.",text))

    def test_identifier_is_whole(self):
        for first,second in [("M7","M71"),("H-08","H-80"),("Group 9","Group 19"),("Site B","Site C")]:
            self.assertIn("check_object_identifier",self.risks(first+" was tested.",second+" was tested."))
        self.assertFalse(m.object_ids("Section 3, Figure 1a, Fig. S2(b) and Table 7."))

    def test_repeated_group_is_ambiguous(self):
        text="P18 was recorded. P18 was estimated. P20 was recorded."
        self.assertNotIn("p18",m.local_bindings(text))
        self.assertNotIn("check_object_fact_pair",self.risks("P20 was recorded.",text))

    def test_tentative_and_asserted(self):
        text="Cohort X may differ. Cohort Y differs."
        self.assertIn("check_object_fact_pair",self.risks("Cohort Y may differ.",text))
        self.assertNotIn("check_object_fact_pair",self.risks("Cohort X may differ.",text))

    def test_number_needs_subject(self):
        text="Arm P lost 10 kg and Arm R lost 2 kg."
        self.assertIn("check_object_fact_pair",self.risks("Arm P lost 2 kg.",text))
        self.assertNotIn("check_object_fact_pair",self.risks("Arm R lost 2 kg.",text))

    def test_identifier_outside_pair(self):
        q=link("Route A lost time.","Route B lost time.",claim="lost time.",source="lost time.")
        self.assertIn("include_subject_in_selection",q["mapping"])

    def test_window_not_assumed_equal(self):
        b="The median covers the acquisition period."
        self.assertIn("confirm_interval_basis",self.risks("The median covers the plotted interval.",b))
        self.assertIn("confirm_interval_basis",self.risks("We used the training window.",b))

    def test_same_window(self):
        for a,b in [("plotted time window","displayed interval"),("simulation period","simulated interval"),
                    ("monitoring phase","monitoring period")]:
            self.assertNotIn("confirm_interval_basis",self.risks("For the "+a,"For the "+b))

    def test_agreement_unsupported(self):
        for b in ("Their compatibility has not yet been verified.","The comparison is pending.",
                  "The estimates have not been compared.","It is unclear whether the estimates are consistent.",
                  "The estimates differ."):
            self.assertIn("agreement_needs_evidence",self.risks("The estimates are consistent.",b))

    def test_agreement_qualified(self):
        for s in ("The estimates are consistent.","We cannot confirm the estimates are consistent.",
                  "Whether the estimates are compatible remains to be tested."):
            self.assertNotIn("agreement_needs_evidence",self.risks(s,s))

    def test_original_qualification(self):
        for a in ("We no longer claim a cause.","We removed the causal claim.",
                  "We softened our conclusion.","We previously assumed wear."):
            v=self.risks(a,"Wear may increase risk.","Wear could play a role.")
            self.assertIn("original_already_qualified",v)
            self.assertIn("check_original_position",v)
            self.assertNotIn("original_position_unprovided",v)

    def test_original_absent(self):
        a="We no longer assume a delay."
        q=r.check(a,["Delay is a possibility."],[job(a,"Delay is a possibility.")])
        self.assertEqual(q["inspect_scope_first"],[1])
        self.assertIn("original_position_unprovided",q["checks"][0]["claim_link"]["cues"])

    def test_no_transition_for_present_tense(self):
        a="Wear could play a role."
        self.assertNotIn("check_original_position",self.risks(a,a,a))

    def test_same_old_new(self):
        self.assertIn("same_passage_before_after",self.risks("We softened the claim.","Wear occurs.","Wear occurs."))

    def test_stance_markup(self):
        a="We no longer claim an effect."
        item=job(a,"Load may rise.",marked=True)
        q=r.check(a,["Load ~~might~~ **may** rise."],[item])
        self.assertIn("original_already_qualified",q["checks"][0]["claim_link"]["cues"])
        self.assertEqual(q["inspect_scope_first"],[1])

    def test_retracted_wording_in_lead(self):
        x=link("We no longer claim that the rate rose.","The rate rose.",claim="the rate rose.")
        self.assertIn("original_position_unprovided",x["cues"])

    def test_private_terms(self):
        self.risks("We no longer require ArchiveTerm.","ArchiveTerm may matter.","ArchiveTerm may matter.")


class DeliveryScope(unittest.TestCase):
    def answer(self,q,a,need="action",**kw):
        part=dict(need=need,ask=q,answer=a,reply=[2,2],**kw)
        return c.audit("R2.1 "+q,"R2.1\n"+a,[dict(source=[1,1],parts=[part])])["answer_checks"][0]["substance"]

    def test_caption_cannot_substitute(self):
        for q,a in [("Identify the exit inside the plan in Fig. 1.","We added it to the caption of Fig. 1."),
                    ("Label the exit on the map.","We added Exit below the map."),
                    ("Mark the endpoint in Panel D and in the caption.","We revised the caption of Panel D."),
                    ("请在图中标出甲站。","已在图注中标出甲站。")]:
            self.assertIn("outside_requested_figure",self.answer(q,a))

    def test_caption_only(self):
        self.assertFalse(self.answer("Explain the units in the caption of Fig. 2.","We added the units to the caption of Fig. 2."))

    def test_missing_location(self):
        self.assertIn("check_in_figure_delivery",self.answer("Place the zone on the map.","We have added the zone."))

    def test_explicitly_deferred(self):
        q="Label the pipe on the diagram."
        self.assertIn("placement_still_open",self.answer(q,"We propose to label the pipe on the diagram."))
        self.assertNotIn("placement_still_open",self.answer(q,"We labelled the pipe on the diagram."))

    def test_specific_completed_actions(self):
        for word in ("marked","labeled","labelled","placed","highlighted"):
            self.assertFalse(self.answer("Label X on the map.",f"We {word} X on the map."))
        self.assertFalse(self.answer("请在图上标出山脊。","已标出图上的山脊。"))

    def test_figure_number_is_not_precise_placement(self):
        out=self.answer("Label X on the map in Fig. 3.","We labelled X in Fig. 3.")
        self.assertIn("check_exact_artwork_location",out)
        self.assertNotIn("check_exact_artwork_location",self.answer("Label X on the map in Fig. 3.",
                         "We labelled X on the map in Fig. 3."))

    def test_destination_mismatch(self):
        q="Mark Lake in Figure 2a."
        self.assertIn("verify_requested_destination",self.answer(q,"Lake is now marked in Figure 2b."))
        self.assertNotIn("verify_requested_destination",self.answer(q,"We marked Lake in Fig. 2(A)."))

    def test_label_in_two_places(self):
        q="Mark Lake inside the map and in the caption."
        a="We labelled Lake inside the map. We also amended the caption."
        self.assertNotIn("outside_requested_figure",self.answer(q,a))

    def test_example_request(self):
        q="Give a worked example."
        self.assertIn("supply_example_itself",self.answer(q,"We gave an example in Section 4."))
        self.assertIn("check_concrete_example",self.answer(q,"We added an example in Table 4.","example"))
        self.assertFalse(self.answer(q,"For example, a 6 h shift yields 3 two-hour slots.","example"))

    def test_other_objects_explanation(self):
        x=self.answer("Why keep X and Y?","We kept X but retained Y because it reduces bias.","reason",target="X")
        self.assertIn("check_which_object",x)

    def test_gap_after_last_request(self):
        q="R1.4 Define ArchiveTerm. Give rates. Also give an example."
        a=c.audit(q,"R1.4\nA rate was 2.",[dict(source=[1,1],parts=[
            dict(need="definition",reply=None,answer=None,ask="Define ArchiveTerm."),
            dict(need="result",reply=[2,2],answer="A rate was 2.",ask="Give rates.")])])
        self.assertFalse(a["inspect_unsplit_source"])
        self.assertNotIn("ArchiveTerm",json.dumps(a))
        spans=a["inspect_unquoted_requests"][0]["offsets"]
        self.assertTrue(any(q[i:j].strip()=="Also give an example." for i,j in spans))
        self.assertFalse(a["coverage_verified"])

    def test_middle_and_tail(self):
        s="State the date. Why this date? Give hours. Also mark the gate."
        spans=c.uncovered_requests(s,["Give hours.","State the date."])
        self.assertEqual([s[i:j].strip() for i,j in spans],["Why this date?","Also mark the gate."])

    def test_no_uncovered_act(self):
        for text,qs in [("Please report hours and give dates.",["report hours","give dates"]),
                        ("报告时长，并说明原因。",["报告时长","说明原因"]),
                        ("State date and time",["State date and time","date"])]:
            self.assertEqual(c.uncovered_requests(text,qs),[])

    def test_skipped_requests(self):
        q=c.audit("Additional information\nPlease also state the units.\n为何如此？","",
                  [dict(source=[1,3],skip="context")])
        self.assertEqual(q["inspect_excluded_requests"],[2,3])
        self.assertFalse(q["coverage_verified"])


if __name__=="__main__":
    unittest.main()

