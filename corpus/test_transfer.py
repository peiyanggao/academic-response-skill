"""Fictional transfer and pairing tests / 虚构的分组、检索和防泄漏用例。"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

from . import pairing, transfer
from .review_links import build
from .review_points import author_fragments, inventory


def fixture():
    plan = dict(summary={"batch": "papers"}, records=[])
    frozen = dict(state="jointly_frozen", batch="papers", approvals=dict(skill=True, collection=True), records=[])
    for i, who in enumerate(("skill", "collection", "sealed", "none"), 1):
        group = ("development", "development", "reserved", "unusable_paper")[i - 1]
        doi = "10.9999/paper-%s" % i
        paths = {role: ["by_doi/" + doi.replace("/", "_") + "/" + role + ".pdf", 3] for role in transfer.ROLES}
        row = dict(doi=doi, ordinal=i, group=group)
        plan["records"].append(dict(row, files=paths))
        frozen["records"].append(dict(row, owner=who, use=group if i < 4 else "excluded",
                                       reserved_by=["collection"] if i == 3 else [], review_label="有审稿标识"))
    return plan, frozen


class Transfer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan, self.lock = fixture()
        self.row = self.plan["records"][0]
        self.batch = self.root / "inbox" / "papers"
        for rel, _ in self.row["files"].values():
            p = self.batch / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("abc", encoding="ascii")

    def test_full_two_party_whitelist(self):
        for owner, ordinal in (("collection", 2), ("skill", 1)):
            self.assertEqual([r["ordinal"] for r in transfer.allowed_records(self.plan, self.lock, owner)], [ordinal])
        for change in (lambda f: f.update(batch="other"), lambda f: f.update(state="pending"),
                       lambda f: f["approvals"].update(collection=1), lambda f: f["records"].pop(),
                       lambda f: f["records"][0].update(ordinal=True), lambda f: f["records"][0].update(ordinal=2),
                       lambda f: f["records"][0].update(reserved_by=["external"]),
                       lambda f: f["records"][1].update(doi="10.9999/paper-1"),
                       lambda f: f["records"][2].update(use="development", owner="skill", reserved_by=[]),
                       lambda f: f["records"][2].update(group="development"),
                       lambda f: f["records"][3].update(use="development", owner="skill")):
            v = deepcopy(self.lock)
            change(v)
            with self.assertRaises(ValueError):
                transfer.allowed_records(self.plan, v, "skill")

    def test_size_is_not_identity(self):
        p = transfer.source(self.batch, self.row, "peer_review")
        p.write_text("xyz", encoding="ascii")
        self.assertEqual(transfer.source(self.batch, self.row, "peer_review"), p)
        p.write_text("longer", encoding="ascii")
        with self.assertRaises(ValueError):
            transfer.source(self.batch, self.row, "peer_review")
        with self.assertRaises(ValueError):
            transfer.source(self.batch, dict(self.row, doi="10.9999/other"), "publication")

    def test_legacy_guard_precedes_old_database_and_document_access(self):
        work = self.root / "unrelated"
        transfer.separate_workspace(work, self.root / "incoming")
        (self.batch / "catalog.csv").write_text("metadata only")
        for p in (self.root / "inbox", self.batch, self.batch / "by_doi"):
            with self.assertRaisesRegex(ValueError, "corpus.transfer"):
                transfer.separate_workspace(work, p)
        index = self.root / "00_语料索引"
        index.mkdir()
        (index / "语料清单.xlsx").touch()
        with self.assertRaisesRegex(ValueError, "corpus.transfer"):
            transfer.separate_workspace(self.root, self.root / "incoming")

    def test_manifest_only_check_never_opens_documents(self):
        folder = self.root / "private"
        plan = dict(summary=dict(batch="papers", pairs=1), records=[self.row])
        transfer.save(folder / "plan.json", plan)
        # The only readable payload is the in-memory metadata.
        with patch.object(transfer, "read", return_value=plan), patch.object(Path, "open", side_effect=AssertionError):
            self.assertEqual(transfer.check_paths(self.root, folder)["listed_paths"], 2)
        p = self.batch / self.row["files"]["peer_review"][0]
        p.write_text("XYZ")
        self.assertEqual(transfer.check_paths(self.root, folder)["listed_paths"], 2)
        p.write_text("longer")
        with self.assertRaises(ValueError):
            transfer.check_paths(self.root, folder)
        with patch.object(transfer, "read", return_value=dict(plan, records=[])), self.assertRaises(ValueError):
            transfer.check_paths(self.root, folder)

    def test_no_open_before_contact_and_no_retry_by_accident(self):
        name = self.root / "screen" / "0001.json"
        contact = self.root / "contacts" / name.name
        def fail(*_):
            self.assertTrue(contact.is_file())
            raise OSError("fictional")
        with patch.object(transfer, "pdf_text", side_effect=fail) as reader:
            self.assertEqual(transfer.extract_one((self.batch, name, self.row)), "failed")
            self.assertEqual(transfer.read(name)["exception"], "OSError")
            with self.assertRaises(FileExistsError):
                transfer.extract_one((self.batch, name, self.row))
            reader.assert_called_once()

    def test_mismatched_publication_prevents_review_read(self):
        name = self.root / "screen" / "0001.json"
        with patch.object(transfer, "pdf_text", return_value=(2, ["10.9999/other"])) as reader:
            self.assertEqual(transfer.extract_one((self.batch, name, self.row)), "check_paper_identity")
            reader.assert_called_once()
            self.assertNotIn("text", transfer.read(name))

    def test_sparse_review_excluded(self):
        name = self.root / "screen" / "0001.json"
        with patch.object(transfer, "pdf_text", side_effect=[(7, [self.row["doi"]]), (2, ["abc", " " * 600])]):
            self.assertEqual(transfer.extract_one((self.batch, name, self.row)), "low_text")
            self.assertNotIn("text", transfer.read(name))

    def test_conflicts_and_old_entries_do_not_enter_new_groups(self):
        current = {"10.9999/%s" % i: dict(title="Title " + str(i), journal="J", published_online="2026-01-12")
                   for i in range(1, 12)}
        current["10.9999/1"]["pmcid"] = "PMC12345"
        current["10.9999/2"]["title"] = "This is a distinctive example title"
        current["10.9999/3"]["family_doi"] = "10.9999/old"
        current["10.9999/4"]["published_online"] = ""
        current["10.9999/5"]["abnormal"] = True
        previous = {"10.9999/old": dict(cohort="test", pmcid="pmc12345", title="This is a distinctive example - title"),
                    "10.9999/6": dict(cohort="holdout"), "10.9999/7": dict(cohort="development"),
                    "10.9999/8": dict(cohort="prior_read")}
        d = transfer.separate(current, previous, {"10.9999/7"}, {}, date(2022, 1, 1), date(2026, 12, 15))
        self.assertEqual(list(d.values())[:8], ["identity_check"] * 3 + ["date_check", "unusable_paper",
                         "legacy_reserved", "previous_development", "previous_exposure"])
        self.assertEqual(list(d.values()).count("reserved"), 1)
        self.assertNotIn("10.9999/old", d)

    def test_pairing_never_loads_other_owner_held_or_warning(self):
        transfer.save(self.root / "plan.json", self.plan)
        self.lock["records"][0]["review_label"] = "无标识"
        transfer.save(self.root / "freeze.json", self.lock)
        with patch.object(pairing, "load_screen") as reader, redirect_stdout(io.StringIO()):
            pairing.run(self.root, self.root / "freeze.json", "skill", self.root / "results")
            reader.assert_not_called()
        stats = transfer.read(self.root / "results/counts.json")
        self.assertEqual(stats["assigned"], 1)
        self.assertEqual(stats["locked_warning"], 1)

    def test_mixed_up_screen_record_rejected(self):
        transfer.save(self.root / "wrong.json", self.plan["records"][1])
        with self.assertRaises(ValueError):
            pairing.load_screen(self.row, self.root / "wrong.json")


class Pairing(unittest.TestCase):
    prompt = ("Would the authors please clarify what the confidence intervals for the plotted measurements express "
              "and how they correspond to values taken repeatedly from the same experimental unit in this comparison?")
    answer = " We have revised the figure to identify each independent unit and define the interval."
    reports = "Reviewer Reports on the Initial Version: Reviewer #1 (Remarks to the Author) "
    letters = "Reviewers' Comments: Reviewer #1: Remarks to the Author. "
    authors = "Author Rebuttal to Initial comments. "

    def test_formats_and_physical_locations(self):
        for head, sep, expected in [(self.reports, self.authors, "sequential"),
                                    (self.letters, self.authors, "letter"),
                                    ("Version 0: Reviewer #1 (Remarks to the Author) ", "To view a copy of this license", "license"),
                                    (self.reports, "Rebuttal 1", "rebuttal"), (self.reports, "Response to Reviewers", "response-heading")]:
            style, _, links = pairing.locate([head, self.prompt, sep, self.prompt, self.answer])
            self.assertEqual(style, expected)
            self.assertEqual(len(links), 1)
            self.assertEqual(links[0]["question"][0], [2, 0])
            self.assertEqual(links[0]["answer"][0], [5, 0])
            self.assertEqual(links[0]["themes"], ["precision"])
            self.assertEqual(links[0]["stage"], "candidate_only")

    def test_no_invented_pair(self):
        for q, reply in [(self.prompt, ""), (self.prompt, self.prompt), (self.prompt, self.answer),
                         (self.prompt, self.prompt + self.answer + self.prompt + self.answer),
                         ("No concern for statistical power. " + self.prompt,
                          "No concern for statistical power. " + self.prompt + self.answer)]:
            self.assertFalse(pairing.locate([self.reports, q, self.authors, reply])[2])
        self.assertFalse(pairing.locate([self.authors, self.letters, self.prompt, self.prompt, self.answer])[2])

    def test_bounds_and_compound_request(self):
        q = self.prompt + " What are the exclusion criteria?"
        style, _, links = pairing.locate([self.letters, q, self.authors, q, self.answer,
                                          "2. Another unrelated topic. We cannot share this file."])
        self.assertEqual(style, "letter")
        self.assertEqual(links[0]["cues"], ["revision_signal"])
        self.assertIn("boundary_check", links[0]["flags"])
        self.assertIn("split_requests", links[0]["flags"])
        self.assertEqual(links[0]["answer"][1][0], 5)

    def test_negative_language_and_nonliterature_reference(self):
        self.assertFalse(pairing.CUES[0]["reference"].search("ancestry LD reference for the population"))
        self.assertFalse(pairing.CUES[1]["disagreement_signal"].search("We did not convey the point clearly"))
        self.assertFalse(pairing.CUES[0]["availability"].search("Could you provide longitudinal data on outcomes"))
        self.assertFalse(pairing.CUES[0]["transfer"].search("Without a repetitive factorization"))



class Recovery(unittest.TestCase):
    def test_recovery_leads_retain_uncertainty(self):
        for head in ("Author Rebuttalsto Initial Comments:", "Author Rebuftals to Inifial Comments:",
                     "Author Rebuttal letter:", "Author Rebuttal, first revision:",
                     "4 Response to Reviewer 1", "1 Referee #1 (Remarks to the Author)"):
            with self.subTest(head=head):
                style, _, leads = pairing.locate([Pairing.reports, Pairing.prompt, head, Pairing.prompt, Pairing.answer])
                self.assertTrue(style.endswith("-recovery"))
                self.assertEqual(len(leads), 1)
                self.assertEqual(leads[0]["question"][0], [2, 0])
                self.assertEqual(leads[0]["answer"][0], [5, 0])
                self.assertEqual(leads[0]["stage"], "candidate_only")
                self.assertIn("round_and_speaker_check", leads[0]["flags"])

    def test_do_not_bridge_letters_or_infer_a_reply_from_a_description(self):
        for head in ("Author Rebuttal letter:", "1 Referee #1 (Remarks to the Author)"):
            prefix = [Pairing.reports, Pairing.prompt]
            for boundary in ("Decision Letter, first revision:", "Version 1:", "Reviewer Reports on the First Revision:"):
                for middle in ([boundary, head], [head, boundary]):
                    with self.subTest(middle=middle):
                        self.assertFalse(pairing.locate(prefix + middle + [Pairing.prompt, Pairing.answer])[2])
            self.assertFalse(pairing.locate(prefix + [head, Pairing.prompt])[2])
        self.assertFalse(pairing.locate([Pairing.reports, Pairing.prompt,
                                         "This file usually contains a rebuttal letter and a report.",
                                         Pairing.prompt, Pairing.answer])[2])

    def test_repeated_speaker_without_initial_report_is_ambiguous(self):
        speaker = "Reviewer #1 (Remarks to the Author)"
        self.assertFalse(pairing.locate([speaker, Pairing.prompt, speaker, Pairing.prompt, Pairing.answer])[2])


class Publication(unittest.TestCase):
    def test_possible_bibliography_preserved_for_context_check(self):
        from .linkage import proposed_spans
        title = "Measuring the reliability of repeated evaluations across sampling sites with changing local conditions"
        link = dict(question=[[1, 0], [1, 6]], answer=[[2, 0], [2, len(title)]])
        for prefix, expected in [("47. Fiction, A. & Example, T. ", ["verify_reference_context"]),
                                 ("Main text. ", [])]:
            spans = proposed_spans(["sample", title], [prefix + title + ". Fiction 10, 11 (2020)."], [link])[0]
            self.assertEqual(len(spans), 1)
            self.assertEqual(spans[0]["flags"], expected)
            self.assertNotIn(title, str(spans))

    def test_count_only_new_unique_phrases_and_offsets(self):
        from .linkage import proposed_spans, span
        question = "Which performance differences can be confirmed in the validation data relative to the unmodified reference series"
        answer = ("The evaluation compared the performance of the reference configuration with the revised equipment "
                  "while retaining the same distribution of input series.")
        q, a = [[1, 0], [1, len(question)]], [[2, 0], [2, len(answer)]]
        links = [{"question": q, "answer": a}]
        pages = ["Introduction. " + answer[:56].strip(), answer[56:].strip()]
        actual = proposed_spans([question, answer], pages, links)[0]
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0]["publication"][0], [1, 14])
        self.assertEqual(actual[0]["publication"][1][0], 2)
        self.assertIn("reference", span(pages, actual[0]["publication"]))
        self.assertFalse(proposed_spans([question, answer], [answer, answer], links)[0])
        self.assertFalse(proposed_spans([question, question], [question], [{"question": q, "answer": q}])[0])

    def test_type_disagreement_does_not_overwrite_metadata(self):
        from .linkage import header_type
        text = ["Brief Communication https://doi.org/10.9999/example"]
        self.assertEqual(header_type(text, "Review"), ("Brief Communication", "check_type"))
        self.assertEqual(header_type(text, ""), ("Brief Communication", "header_only"))
        self.assertEqual(header_type(["Articles https://doi.org/10.9999/demo"], "Article")[1], "agrees")
        self.assertEqual(header_type(["Article referenced elsewhere."], "Letter")[1], "no_header")
        self.assertEqual(header_type(["Diffraction analysis https://doi.org/10.9999/demo"], "Article")[1], "no_header")
        self.assertEqual(header_type(["words " * 80 + "Analysis https://doi.org/10.9999/demo"], "Letter")[1], "no_header")

    def test_locator_bounds(self):
        from .linkage import span
        for c in ([[0, 1], [1, 0]], [[1, -1], [1, 1]], [[1, 2], [1, 1]], [[1, 2], [1, 5]]):
            with self.assertRaises(ValueError):
                span(["abc"], c)

    def test_publication_boilerplate_is_never_support(self):
        from .linkage import proposed_spans
        line = "distribution and reproduction in any medium or format as long as you give appropriate credit to the authors"
        link = dict(question=[[1, 0], [1, 6]], answer=[[2, 0], [2, len(line)]])
        self.assertEqual(proposed_spans(["sample", line], [line], [link]), [[]])


    def test_embedded_notices_preserve_actual_offsets(self):
        from .linkage import proposed_spans, span, words
        before = "This short part is not a match."
        marker = ("Open Access This file is licensed under a Creative Commons Attribution License. "
                  "The following text only concerns conditions for replication of the notice in another venue. "
                  "To view a copy of this license, visit https://creativecommons.org/licenses/by/4.0/.")
        actual = "The revised panel reports each measured value relative to the same baseline across both observation periods."
        answer = [before, marker, actual]
        # A matching sentence inside a notice should not hide the valid, unique match outside it.
        notice = marker.replace("file", "article").replace("The following", actual + " The following")
        pages = [notice, "Results. " + actual]
        links = [dict(question=[[1, 0], [1, len(before)]], answer=[[2, 0], [3, len(actual)]])]
        hit, = proposed_spans(answer, pages, links)[0]
        self.assertEqual(hit["answer_word_offset"], len(words(marker)))
        self.assertEqual(hit["publication"][0], [2, 9])
        self.assertEqual(span(pages, hit["publication"]), actual.rstrip("."))

    def test_fragment_only_and_split_footer(self):
        from .linkage import proposed_spans, notice_ranges
        sentence = "If the intended use is not permitted by statutory regulation further permission may be required"
        item = dict(question=[[1, 0], [1, 1]], answer=[[2, 0], [2, len(sentence)]])
        self.assertEqual(proposed_spans(["Q", sentence], [sentence], [item]), [[]])
        s = ("This peer review file is licensed under a Creative Commons Attribution License. "
             "Please consult the publisher.\nhttps://creativecommons.org/licenses/by/4.0/ At this point the reply resumes.")
        self.assertEqual(notice_ranges(s), [(0, s.index(" At this"))])

    def test_rights_discussion_and_nearby_scientific_sentences(self):
        from .linkage import proposed_spans, notice_ranges
        sentence = "The reviewer asks whether the data license permits independent reproduction of the final figure by readers"
        self.assertEqual(notice_ranges(sentence), [])
        a = "We report the fraction of missing values for each comparison and each time window"
        b = "Results for the smaller sample are shown in the supplement with corresponding uncertainty intervals"
        full = " ".join((a, "unless indicated otherwise in a credit line to the material", b))
        link = dict(question=[[1, 0], [1, 1]], answer=[[2, 0], [2, len(full)]])
        result = proposed_spans(["Q", full], [full], [link])[0]
        self.assertEqual(len(result), 2)
        self.assertEqual(sorted(i["publication"][0][1] for i in result), [0, full.index(b)])


class Identity(unittest.TestCase):
    def test_whole_doi_not_prefix_or_punctuation_stripped(self):
        d = "10.9999/a-1"
        for text in ("https://doi.org/10.9999/A-1.", "DOI 10.9999/\na-\n1", "(10.9999/a-1)"):
            self.assertTrue(transfer.printed_doi(text, d))
        for text in ("10.9999/a-11", "10.9999/a-1.2", "10.9999/a1", "10.9999/a-1/x",
                     "110.9999/a-1", "10.9999/a-1-b", "10.9999/a-1a"):
            self.assertFalse(transfer.printed_doi(text, d))

    def test_unexpected_extra_reservation_fields(self):
        for k, v in [("reserve_condition", "conditional_only"), ("strict_unseen", True),
                     ("holdout_read_permission", 1), ("holdout_read_permission", True),
                     ("doi", "10.9999/Paper-1")]:
            a, b = fixture()
            b["records"][0][k] = v
            with self.assertRaises(ValueError):
                transfer.allowed_records(a, b, "skill")

    def test_private_metadata_guard(self):
        import sqlite3
        from .guard import transfer_blocked, quarantine_check
        a, b = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            paths = [root / name for name in ("plan.json", "freeze.json", "catalog.csv")]
            for i, r in enumerate(a["records"]):
                r["title"] = f"Fictional meteorological series {i}"
            a["records"][3]["group"] = b["records"][3]["group"] = "previous_development"
            transfer.save(paths[0], a)
            transfer.save(paths[1], b)
            paths[2].write_text("doi,title,pmcid\n" + "".join(
                f'{r["doi"]},{r["title"]},PMC111{i}\n' for i, r in enumerate(a["records"])), encoding="utf-8")
            denied = transfer_blocked(*paths, {"10.9999/paper-4", "10.9999/paper-3"})
            self.assertEqual(set(denied), {"10.9999/paper-1", "10.9999/paper-2", "10.9999/paper-3"})
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            db.executescript("CREATE TABLE papers (doi, title, pmcid, cohort, blocked);"
                             "CREATE TABLE assignments (doi, cohort);")
            target = root / "academic-response" / "SKILL.md"
            target.parent.mkdir()
            for token in ("10.9999%2Fpaper-3", "pmc1111", "Fictional  METEOROLOGICAL\n SERIES 0"):
                target.write_text(token, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Restricted paper"):
                    quarantine_check(db, root, denied)
            target.write_text("10.9999/paper-4")
            self.assertEqual(quarantine_check(db, root, denied)["protected"], 3)
            paths[2].write_text(paths[2].read_text().replace("series 0", "series 1"))
            with self.assertRaises(ValueError):
                transfer_blocked(*paths, set())


class FullInventory(unittest.TestCase):
    """These synthetic records test bookkeeping. They cannot establish real-world recall."""

    def assert_retained(self, src, index):
        covered = list(index["units"]) + list(author_fragments(src, index))
        previous = 0
        for item in sorted(covered, key=lambda v: v["begin"]):
            a, b = item["begin"], item["end"]
            self.assertLessEqual(previous, a)
            self.assertFalse(src.text[previous:a].strip())
            self.assertTrue(a < b <= len(src.text))
            for pos in (a, b):
                self.assertEqual(src.absolute(src.position(pos)), pos)
            previous = b
        self.assertFalse(src.text[previous:].strip())

    def test_first_last_unmatched_and_minors(self):
        blocks = [Pairing.reports, "1. " + Pairing.prompt, "2. Italics.", "Minor points",
                  "3. What changed? Please explain and report both counts.",
                  "I am satisfied. However, the caption is missing.",
                  "Author Rebuttal to Initial comments.", Pairing.prompt, Pairing.answer]
        self.assertEqual(len(pairing.locate(blocks)[2]), 1)
        src, data = build(blocks, [Pairing.answer])
        self.assert_retained(src, data)
        self.assertEqual({x["label"] for x in data["units"] if x["label"]}, {"1.", "2.", "3."})
        self.assertGreaterEqual(sum(p["kind"] == "request" and p["label"] == "3." for p in data["units"]), 3)
        self.assertTrue(any(p["kind"] == "concern" for p in data["units"]))
        linked = {n for pair in data["links"] if "answer" in pair for n in pair["units"]}
        self.assertTrue(linked)
        self.assertEqual({data["units"][n]["label"] for n in linked}, {"1."})
        self.assertTrue(data["counts"]["publication_units"])
        self.assertNotIn("caption is missing", json.dumps(data))
        self.assertNotIn("revised the figure", json.dumps(data))

    def test_no_first_point_filter_even_if_nothing_matches(self):
        rows = ["%d. Check token%d." % (j, j) for j in range(1, 83)]
        src, data = build(["Reviewer #2:", *rows, "", "Any other explanation?"])
        self.assert_retained(src, data)
        self.assertEqual(data["links"], [])
        self.assertEqual([u["label"] for u in data["units"] if u["start"] and u["label"]],
                         [str(j) + "." for j in range(1, 83)])
        self.assertEqual(data["units"][-1]["kind"], "request")
        self.assertIn(84, data["low_text"])
        self.assertEqual(data["status"], "requires_source_review")

    def test_round_speaker_and_repeated_numbers(self):
        src, idx = build(["Version 0: Reviewer #1: 1. Why?",
                          "Reviewer #2: 1. Why? 2. Explain.",
                          "Version 1:", "Reviewer #1:", "1. Why?",
                          "2. No further comments, but please correct the caption."])
        self.assert_retained(src, idx)
        keys = [(idx["sections"][u["section"]]["round"], idx["sections"][u["section"]]["speaker"], u["label"])
                for u in idx["units"] if u["kind"] == "request"]
        self.assertEqual(keys, [("V0", "R1", "1."), ("V0", "R2", "1."), ("V0", "R2", "2."),
                                ("V1", "R1", "1."), ("V1", "R1", "2.")])

    def test_units_do_not_confuse_decimals_and_instruments_with_point_numbers(self):
        src, idx = inventory(["审稿人2：1. 请核对3.5的单位？2.请说明图注。", "7T measurements.", "3.5 mm."])
        self.assert_retained(src, idx)
        self.assertEqual([u["label"] for u in idx["units"] if u["start"] and u["label"]], ["1.", "2."])

    def test_unattributed_and_reply_paraphrases_are_a_separate_queue(self):
        src, idx = build(["Please define the missing scale.", "Author Rebuttal to Initial comments.",
                          "Reviewer #1:", "Question 3: What happened to the endpoint?",
                          "We have now updated this section."])
        self.assert_retained(src, idx)
        self.assertEqual({s["role"] for s in idx["sections"]}, {"unassigned", "author"})
        self.assertEqual(idx["counts"]["attributed_pending"], 1)
        self.assertFalse(idx["links"])
        self.assertEqual(len(idx["units"]), 1)

    def test_quoting_a_point_is_not_a_reply(self):
        src, idx = build([Pairing.reports, Pairing.prompt, Pairing.authors, Pairing.prompt])
        self.assert_retained(src, idx)
        self.assertTrue(idx["links"])
        self.assertEqual({v["status"] for v in idx["links"]}, {"quote_only"})
        self.assertEqual(idx["counts"]["reply_units"], 0)
        self.assertFalse(idx["attributed_pending"])

    def test_only_an_identified_appendix_can_precede_its_question_in_file_order(self):
        from .review_links import link_inventory
        from .review_points import index_sections
        src, idx = inventory(["Author response", Pairing.prompt, Pairing.answer,
                              "Round 1", "Reviewer #1:", Pairing.prompt])
        self.assertFalse(link_inventory(src, idx)[1]["links"])
        idx["sections"][-1]["signal"] = "appended_review"
        _, adjusted = link_inventory(src, index_sections(src, idx["style"], idx["sections"]))
        self.assertEqual(len(adjusted["links"]), 1)
        link = adjusted["links"][0]
        self.assertEqual((link["question"][0][0], link["answer"][0][0]), (6, 3))
        self.assertIn("check_speaker", link["flags"])

    def test_version_numbers_replayed_in_a_response_appendix(self):
        src, idx = build(["Version 0:", "Reviewer #1:", Pairing.prompt, "Version 1:",
                          "Reviewer #1:", "A new question?", "To view a copy of this license",
                          "Version 0:", "Reviewer #1:", Pairing.prompt, Pairing.answer,
                          "Version 1:", "Reviewer #1:", "A new question?", "We have revised the text.",
                          "Version 2:", "Reviewer #1:", "Please explain the new table."])
        self.assert_retained(src, idx)
        self.assertEqual([s["round"] for s in idx["sections"] if s["role"] == "reviewer"],
                         ["V0", "V1", "V2"])
        self.assertEqual([src.position(s["begin"])[0] for s in idx["sections"] if s["role"] == "author"], [8])
        self.assertTrue(any(src.position(u["begin"])[0] == 18 for u in idx["units"]))

    def test_unlabelled_text_is_visible_without_claiming_it_is_an_answer(self):
        second = "Could the authors specify the denominator of the table in the new appendix?"
        blocks = [Pairing.reports, Pairing.prompt, second, Pairing.authors, Pairing.prompt,
                  "This interval represents variation between independent sites.", second]
        src, idx = build(blocks)
        self.assert_retained(src, idx)
        self.assertEqual(idx["counts"]["reply_units"], 0)
        self.assertEqual(len(idx["reading_windows"]), 1)
        window = idx["reading_windows"][0]
        self.assertEqual(window["window"][1][0], 6)
        self.assertEqual(idx["links"][window["link"]]["status"], "quote_only")
        self.assertNotIn("independent sites", json.dumps(idx))

    def test_publisher_notice_is_visible_without_becoming_a_question(self):
        notice = ("Open Access This peer review file is licensed under a Creative Commons attribution license. "
                  "You must give appropriate credit. If another use is not permitted, contact the publisher. "
                  "To view a copy of this license, visit https://creativecommons.org/licenses/by/4.0/.")
        real = "Could the authors clarify the data license?"
        src, idx = build(["Reviewer #1:", real, notice, "Please retain the revised table.",
                          "Author response:", notice])
        self.assert_retained(src, idx)
        self.assertEqual(len(idx["notice_ranges"]), 2)
        self.assertEqual(len([u for u in idx["units"] if u["kind"] == "request"]), 2)
        self.assertTrue(any(u["kind"] == "notice" for u in idx["units"]))
        self.assertTrue(any(u["kind"] == "notice" for u in idx["author_units"]))
        self.assertFalse(idx["attributed_pending"])
        self.assertFalse(idx["links"])
        src, idx = inventory(["Reviewer #1:", "Please explain the licence, " + notice, real])
        self.assert_retained(src, idx)
        self.assertTrue(any(u.get("notice_overlap") and u["kind"] == "request" for u in idx["units"]))
        src, idx = inventory(["Reviewer #1:", notice.replace("You must", real + " You must")])
        self.assertFalse(idx["notice_ranges"])
        self.assertTrue(any(u["kind"] == "request" for u in idx["units"]))

    def test_production_mail_does_not_swallow_reviewers(self):
        src, idx = inventory(["Reviewer #2:", "Dear authors,", "Please define the two populations.",
                              "4th July 2024", "Dear authors,", "Your paper will be copyedited next week.",
                              "Please check the proofs.", "Reviewer #2:", "Where are the definitions?"])
        self.assert_retained(src, idx)
        self.assertEqual([(v["role"], src.position(v["begin"])[0]) for v in idx["sections"]],
                         [("reviewer", 1), ("editor", 4), ("reviewer", 8)])
        self.assertEqual(idx["sections"][1]["signal"], "production_letter")
        self.assertEqual([idx["sections"][v["section"]]["role"] for v in idx["units"]
                          if v["kind"] == "request"], ["reviewer", "editor", "reviewer"])

    def test_missing_tail_or_overlap_is_rejected(self):
        from .review_points import index_sections
        src, idx = inventory(["Round 1", "Reviewer #1:", "1. Why?", "Round 2", "Reviewer #1:", "1. Still unclear."])
        self.assert_retained(src, idx)
        self.assertEqual({s["round"] for s in idx["sections"]}, {"round-1", "round-2"})
        with self.assertRaises(ValueError):
            index_sections(src, idx["style"], idx["sections"][:-1])
        broken = deepcopy(idx["sections"])
        broken[-1]["begin"] -= 1
        with self.assertRaises(ValueError):
            index_sections(src, idx["style"], broken)

    def test_positioned_header_and_later_round(self):
        title = "Author Rebuttal to Initial Comments:"
        prefix = "We have now stated the totals."
        blocks = ["Reviewer Reports on the Initial Version:", "Referee #1: 1. Explain the totals.",
                  prefix + "\n" + title, "Reviewer Reports on the First Revision:", "Referee #1: 1. Still unclear."]
        lo = len(prefix) + 1
        src, idx = build(blocks, relocated=[(3, lo, lo + len(title), "reply")])
        self.assert_retained(src, idx)
        self.assertEqual([src.position(s["begin"])[0] for s in idx["sections"] if s["role"] == "author"], [3])
        self.assertEqual(idx["sections"][-1]["round"], "report-first")
        with self.assertRaises(ValueError):
            inventory(blocks, [(3, 1, lo + len(title), "reply")])

    def test_appendix_after_multiple_decisions_keeps_earlier_question_visible(self):
        src, idx = build(["Decision Letter:", "Reviewer #1:", Pairing.prompt,
                          "Second Decision Letter:", "Reviewer #2:", "No further comments.",
                          "Rebuttal 1", Pairing.prompt, Pairing.answer])
        self.assert_retained(src, idx)
        self.assertEqual(len(idx["links"]), 1)
        link = idx["links"][0]
        self.assertEqual(link["question"][0][0], 3)
        self.assertIn("check_round", link["flags"])

    def test_interleaved_late_point_and_unanswered_tail(self):
        src, idx = build(["Reviewer #1:", "1. Why now?", "Response: We have clarified the timing.",
                          "2. Why this data source?", "Response: We have explained our choice.",
                          "Reviewer #2:", "1. The units are missing."])
        self.assert_retained(src, idx)
        self.assertEqual([u["label"] for u in idx["units"] if u["start"] and u["label"]], ["1.", "2.", "1."])
        self.assertEqual([v["answer"][0][0] for v in idx["links"]], [3, 5])
        self.assertEqual(idx["counts"]["reply_units"], 2)
        self.assertTrue(all("check_reply_boundary" in v["flags"] for v in idx["links"]))

    def test_repeated_again_in_later_round_remains_separate(self):
        src, idx = build(["Reviewer Reports on the Initial Version:", "Referee #1:", Pairing.prompt,
                          "Author Rebuttal to Initial Comments:", Pairing.prompt, Pairing.answer,
                          "Reviewer Reports on the First Revision:", "Referee #1:", Pairing.prompt])
        self.assert_retained(src, idx)
        self.assertTrue(idx["links"])
        self.assertEqual({v["question"][0][0] for v in idx["links"]}, {3})
        self.assertTrue(any(src.position(p["begin"])[0] == 9 for p in idx["units"]))

    def test_empty_and_nontext_pages(self):
        for arg in ([], None, "", [None], "single string"):
            with self.assertRaises(ValueError):
                inventory(arg)
        src, idx = build(["", ""])
        self.assert_retained(src, idx)
        self.assertEqual(idx["low_text"], [1, 2])
        self.assertFalse(idx["units"])


class PublicationRun(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.local = Path(folder.name).resolve()
        self.work = self.local / "new"
        self.work.mkdir()
        self.output = self.work / "published"
        self.freeze = self.work / "freeze.json"
        self.plan, self.lock = fixture()
        row = self.plan["records"][0]
        blocks = [Pairing.reports, Pairing.prompt, Pairing.authors, Pairing.prompt, Pairing.answer]
        self.screen = self.work / "screen" / "0001.json"
        item = dict(row, publication_pages=1, doi_on_first_page=True, status="screened",
                    text=blocks, unit="page", units=len(blocks), review_chars=sum(len(t.strip()) for t in blocks))
        for rel, _ in row["files"].values():
            path = self.local / "inbox" / "papers" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("abc")
        transfer.save(self.work / "plan.json", self.plan)
        transfer.save(self.screen, item)
        self.args = (self.local, self.work, self.freeze, "skill", self.output)

    def test_no_content_in_export_and_attempt_first(self):
        from . import publication_check as pc
        transfer.save(self.freeze, self.lock)
        def paper(path):
            self.assertTrue((self.output / "contacts/0001.json").exists())
            self.assertIn("paper-1", str(path))
            return 1, ["Article https://doi.org/10.9999/paper-1\n" + Pairing.answer]
        with patch.object(pc, "pdf_text", side_effect=paper) as reader:
            stats = pc.run(*self.args)
            self.assertEqual(stats["counts"]["linked_papers"], 1)
            item = self.output / "0001.json"
            self.assertEqual(transfer.read(item)["state"], "searched")
            self.assertNotIn("figure to identify", item.read_text())
            self.assertNotIn("confidence intervals", item.read_text())
            with self.assertRaises(ValueError):
                pc.run(*self.args)
            reader.assert_called_once()

    def test_no_implicit_unlock_or_opening_flagged_cases(self):
        from . import publication_check as pc
        self.lock["records"][0]["review_label"] = "unverified"
        transfer.save(self.freeze, self.lock)
        with patch.object(pc, "checked_screen") as screen, patch.object(pc, "pdf_text") as reader:
            self.assertEqual(pc.run(*self.args)["counts"]["locked_warning"], 1)
            reader.assert_not_called()
            screen.assert_not_called()

    def test_wrong_identity_does_not_make_links(self):
        from . import publication_check as pc
        transfer.save(self.freeze, self.lock)
        with patch.object(pc, "pdf_text", return_value=(1, ["10.9999/paper-10"])):
            self.assertEqual(pc.run(*self.args)["counts"]["check_paper_identity"], 1)
        self.assertFalse(transfer.read(self.output / "0001.json")["links"])

    def test_interrupted_publication_lookup_still_keeps_all_requests(self):
        from . import publication_check as pc
        transfer.save(self.freeze, self.lock)
        with patch.object(pc, "pdf_text", side_effect=OSError("unreadable")):
            stats = pc.run(*self.args)
        self.assertEqual(stats["counts"]["publication_read_failed"], 1)
        idx = transfer.read(self.output / "review-inventory/0001.json")
        self.assertTrue(idx["units"])
        self.assertEqual(idx["counts"]["publication_units"], 0)
        self.assertNotIn("confidence intervals", json.dumps(idx))

    def test_check_only_blocked_before_screen_or_publication_reads(self):
        from . import publication_check as pc
        transfer.save(self.freeze, self.lock)
        transfer.save(self.work / "snapshot-check/selection.json", {"rows": [self.plan["records"][0]]})
        with patch.object(pc, "checked_screen") as read1, patch.object(pairing, "checked_screen") as read2:
            with redirect_stdout(io.StringIO()):
                pairing.run(self.work, self.freeze, "skill", self.work / "pairs")
            stats = pc.run(*self.args)
            self.assertEqual(stats["counts"]["check_only"], 1)
            self.assertEqual(transfer.read(self.work / "pairs/counts.json")["check_only"], 1)
            read1.assert_not_called()
            read2.assert_not_called()

    def test_no_pair_still_gets_inventory_and_zero_counts(self):
        transfer.save(self.freeze, self.lock)
        item = transfer.read(self.screen)
        item["text"] = ["Reviewer #2:", "1. " + Pairing.prompt * 3, "2. Explain.", "3. Fix this."]
        item.update(units=len(item["text"]), review_chars=sum(len(s.strip()) for s in item["text"]))
        self.screen.write_text(json.dumps(item))
        with redirect_stdout(io.StringIO()):
            pairing.run(self.work, self.freeze, "skill", self.output)
        stats = transfer.read(self.output / "counts.json")
        self.assertEqual((stats["candidates"], stats["indexed_papers"], stats["reply_units"]), (0, 1, 0))
        idx = transfer.read(self.output / "review-inventory/0001.json")
        self.assertEqual({u["label"] for u in idx["units"] if u["label"]}, {"1.", "2.", "3."})
        self.assertNotIn("confidence intervals", json.dumps(idx))

    def test_incorrect_scope_blocked_before_read(self):
        from . import publication_check as pc
        transfer.save(self.freeze, self.lock)
        state = transfer.read(self.screen)
        state["ordinal"] = True
        self.screen.write_text(json.dumps(state))
        with patch.object(pc, "pdf_text") as reader:
            with self.assertRaises(ValueError):
                pc.run(*self.args)
            reader.assert_not_called()
