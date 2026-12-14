"""Check an isolated copy of the tracked sources. Uses Git and Python's standard library."""
import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DIRS = {"materials", "evaluation", "cases", "dist", "knowledge/offline"}
SENSITIVE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:github_pat_|gh[pousr]_)[a-zA-Z0-9_]{24,}"
    r"|sk-(?:proj-)?[a-zA-Z0-9_-]{32,}|/(?:Users|home)/[^/\s\"']+/|/private/tmp/[A-Za-z0-9]"
)
# Reserved IDs from the two original holdouts and the paired follow-up trial.
HOLDOUT = re.compile(r"(?<![A-Za-z0-9])[TVFS]0[1-8](?![A-Za-z0-9])")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def copy_inputs(dest, staged):
    """Exclude local datasets even on a machine that has the complete research tree."""
    files = {}
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if not entry:
            continue
        meta, name = entry.split("\t", 1)
        mode, obj, stage = meta.split()
        require(mode in ("100644", "100755") and stage == "0", f"Not a regular file: {name}")
        files[name] = obj
    if not staged:
        for name in git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"):
            if name:
                files.setdefault(name, None)
    require(files, "No project files")
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=ROOT,
        input=b"".join(name.encode() + b"\0" for name in files), stdout=subprocess.PIPE
    )
    require(ignored.returncode == 1, f"Check .gitignore and tracked paths: {ignored.stdout.decode()}")
    for name, obj in files.items():
        source = ROOT / name
        require(not any(name.startswith(d + "/") for d in LOCAL_DIRS), f"Local data: {name}")
        require(name in (".gitignore", ".gitattributes") or
                source.suffix in (".md", ".py", ".yml", ".yaml") or name == "knowledge/cases.json",
                f"Unexpected file type: {name}")
        if staged:
            data = git("cat-file", "blob", obj)
        else:
            require(source.is_file() and source.resolve() == source, f"Missing file or symlink: {name}")
            data = source.read_bytes()
        text = data.decode("utf-8")
        require("\0" not in text and not SENSITIVE.search(text), f"Review private data in {name}")
        if name.startswith(("academic-response/", "knowledge/")) or name.endswith(".md"):
            require(not HOLDOUT.search(text), f"Holdout identifier in {name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return len(files)


def check_links(root):
    count = 0
    for md in root.rglob("*.md"):
        for link in re.findall(r"\]\(([^)\n]+)\)", md.read_text(encoding="utf-8")):
            url = urlsplit(link)
            if url.scheme == "https" and url.hostname and not url.username:
                continue
            require(not url.scheme and not url.netloc, f"Unexpected URL in {md.name}")
            path = (md.parent / unquote(url.path)).resolve() if url.path else md
            require(root in path.parents and path.is_file(), f"Missing link in {md.name}: {link}")
            if url.fragment.startswith("issue-"):
                require(f'id="{url.fragment}"' in path.read_text(encoding="utf-8"), link)
            count += 1
    return count


def check_archive(root, archive):
    """Verify the actual distribution against the isolated checkout, not the builder's file list."""
    expected = {p.relative_to(root).as_posix() for p in (root / "academic-response").rglob("*")
                if p.is_file()}
    with ZipFile(archive) as package:
        require(sorted(package.namelist()) == sorted(expected), "Missing, repeated or extra runtime files")
        for name in expected:
            require(package.read(name) == (root / name).read_bytes(), f"Different bytes in {name}")

    # Exercise two failure paths on the disposable copy. Neither may overwrite the ZIP.
    original = archive.read_bytes()
    guide = root / "academic-response/references/followups.md"
    content = guide.read_bytes()
    try:
        for suffix, reason in ((b"\nD99.1\n", "Unknown follow-up case"),
                               (b"\n", "Choose a new path")):
            guide.write_bytes(content + suffix)
            build = subprocess.run([sys.executable, "-B", "scripts/build_skill.py", "--zip", str(archive)],
                                   cwd=root, capture_output=True, text=True)
            require(build.returncode != 0 and reason in build.stderr, f"Expected rejection: {reason}")
            require(archive.read_bytes() == original, "Rejected build changed existing ZIP")
    finally:
        guide.write_bytes(content)
    print(f"Verified {len(expected)} packaged files and two rejected builds.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Use only the Git index, ignoring unstaged edits")
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        n = copy_inputs(root, opts.staged)
        links = check_links(root)
        print(f"Checked {n} source files and {links} local links.", flush=True)
        for command in (["knowledge/build.py", "--check"],
                        ["scripts/build_skill.py", "--zip", "dist/academic-response.zip"]):
            subprocess.run([sys.executable, "-B", *command], cwd=root, check=True)
        archive = root / "dist/academic-response.zip"
        check_archive(root, archive)
        print("ZIP SHA-256", hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
