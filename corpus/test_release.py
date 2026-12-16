"""Test the release boundary on a disposable development library. / 在临时开发库中验证发布范围。"""
import copy
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo


class SelectionTest(unittest.TestCase):
    def test_no_private_files_in_release(self):
        from scripts import build_skill as b
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            files = ["scripts/build_skill.py", "knowledge/cases.json", "knowledge/runtime_cases.json"]
            runtime = ["academic-response/" + name for name in b.FILES]
            for name in files + runtime:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(b.ROOT / name, target)
            for name in ("corpus-local/inbox/article.pdf", "materials/review.pdf",
                         "academic-response/private/requests.json", "academic-response/references/letter.md",
                         "academic-response/sheet.json", "academic-response/scripts/revision.docx"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("fictional unpublished passage", encoding="utf-8")
            subprocess.run([sys.executable, "-B", "scripts/build_skill.py", "--zip", "release.zip"],
                           check=True, cwd=root, capture_output=True)
            with ZipFile(root / "release.zip") as archive:
                actual = sorted((e.filename, e.file_size) for e in archive.infolist())
                for name in runtime:
                    self.assertEqual(archive.read(name), (root / name).read_bytes())
            self.assertEqual(actual, sorted((name, (root / name).stat().st_size) for name in runtime))
            self.assertFalse(any(name.endswith((".docx", ".pdf", "letter.md", "sheet.json", "requests.json"))
                                 for name, _ in actual))

    def test_growing_library_does_not_change_archive(self):
        here = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for rel in ("scripts/build_skill.py", "knowledge/build.py", "knowledge/cases.json",
                        "knowledge/runtime_cases.json"):
                (root / rel).parent.mkdir(exist_ok=True)
                shutil.copyfile(here / rel, root / rel)
            for path in (here / "academic-response").rglob("*"):
                if path.is_file() and path.suffix in (".md", ".py", ".yaml", ".json"):
                    dest = root / path.relative_to(here)
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copyfile(path, dest)

            def run(*args, reject=False):
                p = subprocess.run([sys.executable, "-B", *args], cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, not reject, p.stderr)
                return p.stderr

            run("scripts/build_skill.py", "--zip", "before.zip")
            source = root / "knowledge/cases.json"
            data = json.loads(source.read_bytes())
            papers = data["papers"]
            first = papers[0]
            added = copy.deepcopy(first["issues"][0])
            added["id"] = first["code"] + "." + str(len(first["issues"]) + 1)
            first["issues"].append(added)
            another = copy.deepcopy(first)
            new = "D%02d" % (len(papers) + 1)
            another.update(code=new, doi="10.9999/test-only", issues=[dict(added, id=new + ".1")])
            for role, record in another["sources"].items():
                record["file"] = f"development/{new}/{role}.pdf"
            papers.append(another)
            source.write_text(json.dumps(data), encoding="utf-8")
            run("knowledge/build.py")
            run("knowledge/build.py", "--check")
            self.assertTrue((root / "knowledge/cases" / (new + ".md")).exists())
            self.assertIn(added["id"], (root / "knowledge/index.md").read_text(encoding="utf-8"))
            run("scripts/build_skill.py", "--zip", "after.zip")
            self.assertEqual((root / "before.zip").read_bytes(), (root / "after.zip").read_bytes())
            selection = root / "knowledge/runtime_cases.json"
            selected = json.loads(selection.read_bytes())
            selected["papers"][0]["issues"].append(99999)
            selection.write_text(json.dumps(selected), encoding="utf-8")
            self.assertIn("Missing or repeated selected issue", run("scripts/build_skill.py", reject=True))
            selected["papers"][0]["doi"] = "10.9999/reassigned"
            selection.write_text(json.dumps(selected), encoding="utf-8")
            self.assertIn("changed paper", run("scripts/build_skill.py", reject=True))

    def test_tampered_archive_or_installed_copy_fails_before_use(self):
        from scripts import build_skill as b, check_repo
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            folder = root / "academic-response"
            for name in b.FILES:
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(b.SKILL / name, path)
            b.verify_install(folder)
            target = folder / "references/chat.md"
            body = target.read_bytes()
            change = b"X" + body[1:]
            self.assertNotEqual(body, change)
            target.write_bytes(change)
            with self.assertRaisesRegex(ValueError, "Installation content mismatch"):
                b.verify_install(folder)
            target.write_bytes(body)
            for problem in ("changed", "missing", "link", "extra"):
                archive = root / (problem + ".zip")
                with ZipFile(archive, "w") as package:
                    for name in b.FILES:
                        f = folder / name
                        info = ZipInfo("academic-response/" + name)
                        if f == target and problem == "missing":
                            continue
                        if f == target and problem == "link":
                            info.external_attr = 0o120777 << 16
                        package.writestr(info, change if f == target and problem == "changed" else f.read_bytes())
                    if problem == "extra":
                        package.writestr("academic-response/extra.txt", b"")
                dest = root / "unpacked"
                with self.subTest(problem=problem):
                    with self.assertRaises(ValueError):
                        b.unpack_verified(archive, dest)
                    self.assertFalse(dest.exists())
                    with self.assertRaises(ValueError):
                        check_repo.check_archive(root, archive)


class PrivateScreenTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("CREATE TABLE papers(doi,title,pmcid,cohort,blocked);"
                              "CREATE TABLE assignments(doi,cohort);")
        self.doi = "10.9999/fictional-screen"
        self.title = "Fictional identity for the distribution check"
        self.db.execute("INSERT INTO papers VALUES(?,?,?,?,?)",
                        (self.doi, self.title, "PMC999912345", "holdout", 1))

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_all_distribution_surfaces_and_normalized_identities(self):
        from .guard import quarantine_check
        cases = {"README.md": self.doi, "docs/validation.md": self.doi.upper(),
                 "knowledge/index.md": self.doi.replace("/", "%252f"), ".gitignore": self.doi.replace("/", "＿"),
                 "academic-response/SKILL.md": self.doi.replace("/", "_"),
                 ".github/workflows/check.yml": self.doi.replace("/", "%2F"),
                 "scripts/test_runtime.py": self.title.upper().replace(" ", "\n"),
                 ".github/pull_request_template.md": "pmc999912345", "corpus/example.py": self.doi,
                 "academic-response/agents/openai.yaml": self.doi, ".gitattributes": self.doi}
        for name, text in cases.items():
            path = self.put(name, text)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Restricted paper"):
                quarantine_check(self.db, self.root)
            path.write_text("ok", encoding="utf-8")
        self.assertEqual(quarantine_check(self.db, self.root)["files"], len(cases))
        self.put("future/file.md", self.doi)
        with self.assertRaisesRegex(ValueError, "Restricted paper"):
            quarantine_check(self.db, self.root, isolated=True)
        self.put("future/file.md", "ok")
        self.put("scripts/" + self.doi.replace("/", "_") + ".py", "ok")
        with self.assertRaisesRegex(ValueError, "Restricted paper"):
            quarantine_check(self.db, self.root)

    def test_private_folder_is_out_of_scope_and_links_are_rejected(self):
        from .guard import quarantine_check
        private = self.put("knowledge/offline/reserved.md", self.doi)
        self.put("corpus-local/plan.json", self.doi)
        self.assertEqual(quarantine_check(self.db, self.root)["files"], 0)
        (self.root / "README.md").symlink_to(private)
        with self.assertRaisesRegex(ValueError, "Unexpected public path"):
            quarantine_check(self.db, self.root)

    def test_exception_is_exact_and_cannot_override_a_reservation(self):
        from . import guard
        doi = "10.9999/demonstration"
        extra = {doi: dict(title="Fictional demonstration only", pmcid="", release_group="development")}
        url = "https://static-content.springer.com/esm/art%3A10.9999%2Fdemonstration/MediaObjects/demo.pdf"
        links = " ".join(f"[source]({url}#page={i})" for i in (2, 8))
        name = "docs/validation.md"
        self.put(name, links)
        with self.assertRaisesRegex(ValueError, "Restricted paper"):
            guard.quarantine_check(self.db, self.root, extra)
        with patch.object(guard, "REVIEW_PDF", hashlib.sha256(url.encode()).hexdigest()):
            self.assertEqual(guard.quarantine_check(self.db, self.root, extra)["approved_links"], 2)
            for text in (links + doi, links + links, links.replace("page=8", "page=9"),
                         links.replace("demo.pdf", "other.pdf"), links + " " + extra[doi]["title"]):
                self.put(name, text)
                with self.assertRaises(ValueError):
                    guard.quarantine_check(self.db, self.root, extra)
            self.put(name, links)
            self.put("scripts/example.py", links)
            with self.assertRaisesRegex(ValueError, "Restricted paper"):
                guard.quarantine_check(self.db, self.root, extra)
            self.put("scripts/example.py", "")
            extra[doi]["release_group"] = "reserved"
            with self.assertRaisesRegex(ValueError, "Restricted paper"):
                guard.quarantine_check(self.db, self.root, extra)
            extra[doi]["release_group"] = "development"
            self.db.execute("INSERT INTO assignments VALUES (?,?)", (doi, "test"))
            with self.assertRaisesRegex(ValueError, "Restricted paper"):
                guard.quarantine_check(self.db, self.root, extra)

    def test_distribution_requires_a_complete_local_screen(self):
        from scripts import check_repo
        local = self.root / "local"
        with self.assertRaisesRegex(ValueError, "Missing local library"):
            check_repo.check_private(self.root, 0, local, required=True)
        self.put("local/library.sqlite3", "")
        with self.assertRaisesRegex(ValueError, "Missing transfer metadata"):
            check_repo.check_private(self.root, 0, local, required=True)
        for batch in ("../other", "/other", ".", "..", ""):
            self.put("local/synthesis-v05/plan.json", json.dumps({"summary": {"batch": batch}}))
            with self.assertRaisesRegex(ValueError, "Invalid batch name"):
                check_repo.transfer_paths(local)
        self.put("local/synthesis-v05/plan.json", json.dumps({"summary": {"batch": "example"}}))
        with self.assertRaisesRegex(ValueError, "Incomplete transfer metadata"):
            check_repo.transfer_paths(local)


if __name__ == "__main__":
    unittest.main()
