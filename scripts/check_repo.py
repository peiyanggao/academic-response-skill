"""Check an isolated copy of the tracked sources. Uses Git and Python's standard library. / 用 Git 和 Python 标准库检查已跟踪源码的隔离副本。"""
import argparse
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DIRS = {"materials", "evaluation", "cases", "dist", "knowledge/offline", "corpus-local"}
PROJECT_DOCS = {"docs/validation.md", ".github/pull_request_template.md"}
SENSITIVE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:github_pat_|gh[pousr]_)[a-zA-Z0-9_]{24,}"
    r"|sk-(?:proj-)?[a-zA-Z0-9_-]{32,}|/(?:Users|home)/[^/\s\"']+/|/private/tmp/[A-Za-z0-9]"
)
# Reserved IDs from the two original holdouts and the paired follow-up trial. / 两个初始留出集与配对追问试验的保留编号。
HOLDOUT = re.compile(r"(?<![A-Za-z0-9])[TVFS]0[1-8](?![A-Za-z0-9])")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def copy_inputs(dest, staged):
    """Exclude local datasets even on a machine that has the complete research tree. / 即使本机有完整研究目录，也排除本地数据集。"""
    files = set(git("ls-files", "--cached", "-z").decode().split("\0")) - {""}
    if not staged:
        files.update(filter(None, git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")))
    require(not git("ls-files", "--killed", "-z"), "Conflicting paths / 存在冲突路径")
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=ROOT,
        input=b"".join(name.encode() + b"\0" for name in files), stdout=subprocess.PIPE
    )
    require(ignored.returncode in (0, 1), "Could not check .gitignore / 无法检查排除规则")
    blocked = set(filter(None, ignored.stdout.decode().split("\0")))
    if not staged:
        # A file removed from both the allowlist and the working tree can still be in the index.
        files -= {name for name in blocked if not os.path.lexists(ROOT / name)}
    require(files, "No project files / 没有项目文件")
    require(files.isdisjoint(blocked),
            f"Check .gitignore and tracked paths / 检查 .gitignore 与跟踪路径: {sorted(files & blocked)}")
    for name in sorted(files):
        source = ROOT / name
        require(not any(name.startswith(d + "/") for d in LOCAL_DIRS), f"Local data / 本地资料: {name}")
        require(name in (".gitignore", ".gitattributes") or
                source.suffix in (".md", ".py", ".yml", ".yaml") or
                name in ("knowledge/cases.json", "knowledge/runtime_cases.json", "academic-response/references/contexts.json",
                         "docs/stars.svg"),
                f"Unexpected file type / 非预期文件类型: {name}")
        if staged:
            require(not source.is_symlink(), "Symlink / 符号链接 " + name)
            data = git("show", ":" + name)
        else:
            require(source.is_file() and source.resolve() == source, f"Missing file or symlink / 文件缺失或为符号链接: {name}")
            data = source.read_bytes()
        text = data.decode("utf-8")
        require("\0" not in text and not SENSITIVE.search(text), f"Review private data in / 检查是否含有私人数据 {name}")
        if name.startswith(("academic-response/", "knowledge/")) or name.endswith(".md"):
            require(not HOLDOUT.search(text), f"Holdout identifier in / 发现留出集编号 {name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return len(files)


def require_bilingual(text, label):
    """Check for prose in both scripts. / 检查是否有中英文说明。"""
    prose = re.sub(r"<!--.*?-->|https?://\S+|`[^`]*`", "", text, flags=re.S)
    require(re.search(r"(?<![A-Za-z])[A-Za-z]{3,}(?![A-Za-z])", prose) and re.search(r"[一-鿿]{2,}", prose),
            f"Expected English and Chinese / 需要中英文说明: {label}")


def require_english(text, label):
    """Check project prose while leaving code examples, paths and URLs alone."""
    prose = re.sub(r"<!--.*?-->|```.*?```|`[^`]*`|https?://\S+", " ", text, flags=re.S)
    require(re.search(r"[A-Za-z]{3,}", prose) and not re.search(r"[一-鿿]", prose),
            f"Use English for GitHub project text: {label}")


def check_languages(root):
    for md in root.rglob("*.md"):
        name = md.relative_to(root).as_posix()
        body = md.read_text(encoding="utf-8")
        if name in PROJECT_DOCS:
            require_english(body, name)
            continue
        title = re.search(r"^# (.+)$", body, re.M)
        require(title, f"Missing title / 缺少标题: {name}")
        if name != "README.md":
            require_bilingual(title[1], name)
        if name == "academic-response/references/sources.md":
            # This generated table shares page numbers across languages.
            # 此表由脚本生成，中英文共用页码。
            for row in body.splitlines():
                if row.startswith("| D"):
                    require_bilingual(row.split("|")[1], name)
            continue
        if name == "README.md":
            # The two titles introduce the translations without a visible language menu.
            body, marker, chart = body.partition("<!-- star-history -->")
            require(marker and chart.count("](docs/stars.svg)") == 1, "Missing shared star chart")
            for block in chart.strip().split("\n\n"):
                require_bilingual(block, "Star history")
            sections = re.split(r'^<a id="(english|中文)"></a>$', body, flags=re.M)
            require(sections[1::2] == ["english", "中文"], "Missing README translation")
            require(all(part.lstrip().startswith("# ") for part in sections[2::2]), "Missing README title")
        else:
            sections = re.split(r"^## (English|中文)$", body, flags=re.M)
            require(sections[1::2] == ["English", "中文"] and
                    "[English](#english) · [中文](#中文)" in sections[0],
                    f"Missing language section or switch / 缺少语言分区或跳转: {name}")
        en, zh = sections[2], sections[4]
        for chunk, pattern in ((en, r"[a-zA-Z]{3,}"), (zh, r"[一-鿿]{2,}")):
            for part in chunk.strip().split("\n\n"):
                if part.startswith(('<a id=', '```')) or '](https://doi.org/' in part and part.startswith('['):
                    continue
                require(re.search(pattern, part), f"Check translation / 请检查译文: {name} {part[:48]}")

        def structure(section):
            links = re.findall(r"\]\(([^)\n]+)\)", section)
            links = sorted(re.sub(r"#(?:english|中文)$|(?<=\d)-en$", "", link)
                           for link in links if not link.startswith("#"))
            return (len(section.strip().split("\n\n")), section.count("\n## "), section.count("\n### "),
                    section.count("\n|"), section.count("\n- "), links,
                    sorted(re.findall(r"D\d+\.\d+", section)))

        require(structure(en) == structure(zh),
                f"Language structure, links or case IDs differ / 双语结构、链接或案例编号不一致: {name}")

    for name, keys in (("academic-response/agents/openai.yaml", ("display_name", "short_description", "default_prompt")),
                       ("academic-response/SKILL.md", ("description",)),
                       (".github/workflows/check.yml", ("name",))):
        body = (root / name).read_text(encoding="utf-8")
        for key in keys:
            labels = re.findall(rf"^[ \t-]*{key}:[ \t]*(.+)$", body, re.M)
            require(labels, f"Missing label / 缺少说明: {name} {key}")
            for label in labels:
                if name == ".github/workflows/check.yml":
                    require_english(label, f"{name} {key}")
                else:
                    require_bilingual(label, f"{name} {key}")
                if key == "default_prompt":
                    require("$academic-response" in label, "Wrong skill in prompt / 默认提示中的技能名不符")
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        pr = payload["pull_request"]
        require_english(pr["title"], "Pull request title")
        require_english(pr["body"] or "", "Pull request description")



def check_links(root):
    count = 0
    for md in root.rglob("*.md"):
        for link in re.findall(r"\]\(([^)\n]+)\)", md.read_text(encoding="utf-8")):
            url = urlsplit(link)
            if url.scheme == "https" and url.hostname and not url.username:
                continue
            require(not url.scheme and not url.netloc, f"Unexpected URL in / 非预期链接 {md.name}")
            path = (md.parent / unquote(url.path)).resolve() if url.path else md
            require(root in path.parents and path.is_file(), f"Missing link in / 缺失链接 {md.name}: {link}")
            fragment = unquote(url.fragment)
            if fragment in ("english", "中文"):
                if path == root / "README.md":
                    heading = f'<a id="{fragment}"></a>'
                else:
                    heading = "## English" if fragment == "english" else "## 中文"
                require(heading in path.read_text(encoding="utf-8").splitlines(), link)
            if url.fragment.startswith("issue-"):
                require(f'id="{url.fragment}"' in path.read_text(encoding="utf-8"), link)
            count += 1
    return count


def check_archive(root, archive, *, paths_and_sizes=False):
    """Verify the actual distribution against the isolated checkout, not the builder's file list. / 用隔离副本逐项核对实际打包文件。"""
    expected = {p.relative_to(root).as_posix() for p in (root / "academic-response").rglob("*")
                if p.is_file()}
    with ZipFile(archive) as package:
        entries = sorted((item.filename, item.file_size) for item in package.infolist())
        require(entries == sorted((name, (root / name).stat().st_size) for name in expected),
                "Unexpected paths or sizes / 运行文件路径或大小不符")
        for entry in package.infolist():
            require(not stat.S_ISLNK(entry.external_attr >> 16),
                    "Archive symlink / 包中含符号链接 " + entry.filename)
            if not paths_and_sizes:
                require(package.read(entry) == (root / entry.filename).read_bytes(),
                        "Archive content mismatch / 运行文件内容不符 " + entry.filename)

    # Failed builds must preserve the ZIP. / 在临时副本中确认构建失败时原包保持不变。
    def archive_state():
        return archive.stat().st_size if paths_and_sizes else archive.read_bytes()

    original = archive_state()
    mode = ["--paths-and-sizes"] if paths_and_sizes else []
    trials = (("followups.md", b"\nD99.1\n", "Unknown follow-up case"),
              ("decision.md", b"\nD99.1\n", "Unknown decision case"),
              ("strategy.md", b"\nD99.1\n", "Unknown runtime case"),
              ("strategy.md", b"\nR99\n", "Unknown decision rule"),
              ("patterns.md", b"\n| R01 | C | Bad |\n", "Check bilingual decision table"),
              ("patterns.md", b"\n10.0000/fake\n", "Identifying detail in guidance"),
              ("strategy.md", b"\ncorpus-local/private/fake\n", "Local material"),
              ("reply.md", b"\nS9999.99\n", "Private case identifier"),
              ("contexts.json", b"\n", "Outdated contexts.json"),
              ("contexts.json", None, "Outdated contexts.json"),
              ("sources.md", None, "Outdated sources.md"),
              ("decision.md", b"\n", "Choose a new path"))
    if paths_and_sizes:
        # The two equal-size substitutions require content comparison.
        trials = [trial for trial in trials if trial[1] is not None]
    for name, suffix, reason in trials:
        guide = root / "academic-response/references" / name
        content = guide.read_bytes()
        try:
            # A same-length substitution must also fail. / 等长替换同样必须被拒绝。
            changed = content + suffix if suffix is not None else re.sub(rb"[0-9]", b"X", content, count=1)
            require(len(changed) != len(content) if paths_and_sizes else changed != content,
                    "Missing mutation / 未改动测试样本")
            guide.write_bytes(changed)
            build = subprocess.run([sys.executable, "-B", "scripts/build_skill.py", "--zip", str(archive), *mode],
                                   cwd=root, capture_output=True, text=True)
            require(build.returncode != 0 and reason in build.stderr, f"Expected rejection / 预期构建应被拒绝: {reason}")
            require(archive_state() == original, "Existing ZIP changed / 原 ZIP 有改动")
        finally:
            guide.write_bytes(content)
    print(f"Verified {len(expected)} packaged files and {len(trials)} rejected builds. / "
          f"已检查 {len(expected)} 个打包文件和 {len(trials)} 次构建拒绝。")


def transfer_paths(local, supplied=None):
    """Use the local transfer metadata when present. Never read the articles."""
    if supplied:
        paths = [p.resolve() for p in supplied]
    else:
        base = local / "synthesis-v05"
        plan = base / "plan.json"
        if not plan.exists():
            return []
        batch = json.loads(plan.read_text(encoding="utf-8"))["summary"]["batch"]
        require(isinstance(batch, str) and batch not in ("", ".", "..") and Path(batch).name == batch
                and "\\" not in batch, "Invalid batch name / 批次名称异常")
        paths = [plan, base / "coordination/joint-v1.json", local / "inbox" / batch / "catalog.csv"]
        require(all(p.resolve() == p for p in paths), "Unexpected metadata path / 元数据路径异常")
    require(all(p.is_file() for p in paths), "Incomplete transfer metadata / 缺少转入身份核查文件")
    return paths


def check_private(root, n, local, supplied=None, required=False):
    db = local / "library.sqlite3"
    metadata = transfer_paths(local, supplied)
    if required or metadata:
        require(db.is_file(), "Missing local library / 缺少本地库")
    if required:
        require(metadata, "Missing transfer metadata / 缺少转入身份清单")
    if db.is_file():
        require((root / "corpus/guard.py").is_file(), "Missing release guard / 缺少隔离检查程序")
        subprocess.run([sys.executable, "-B", "-m", "corpus.guard", str(db),
                        *map(str, metadata), "--isolated-count", str(n)], cwd=root, check=True)
    if not metadata:
        print("Private transfer screening skipped. Run --require-private locally before distribution. / "
              "未核转入身份，分发前请在本地用 --require-private 核查。", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Use only the Git index, ignoring unstaged edits / 仅读取 Git 暂存区")
    parser.add_argument("--transfer", nargs=3, metavar=("PLAN", "FREEZE", "CATALOG"), type=Path,
                        help="Screen private transfer identities using metadata only / 仅用元数据保护转入批次")
    parser.add_argument("--require-private", action="store_true",
                        help="Require the private database and transfer screen before release / 分发前必须完成本地双重隔离核查")
    parser.add_argument("--paths-and-sizes", action="store_true",
                        help="Compare file inventories by path and size and run source tests without file digests")
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        n = copy_inputs(root, opts.staged)
        check_languages(root)
        links = check_links(root)
        check_private(root, n, ROOT / "corpus-local", opts.transfer, opts.require_private)
        print(f"Checked {n} source files and {links} local links. / 已检查 {n} 个源文件和 {links} 个本地链接。", flush=True)
        mode = ["--paths-and-sizes"] if opts.paths_and_sizes else []
        for command in (["knowledge/build.py", "--check", *mode],
                        ["scripts/build_skill.py", "--zip", "dist/academic-response.zip", *mode]):
            subprocess.run([sys.executable, "-B", *command], cwd=root, check=True)
        archive = root / "dist/academic-response.zip"
        check_archive(root, archive, paths_and_sizes=opts.paths_and_sizes)
        # Never execute an archive whose contents have only been checked by size.
        test_args = [] if opts.paths_and_sizes else [str(archive)]
        for script in ("scripts/test_runtime.py", "scripts/test_assessment.py", "scripts/test_delivery.py"):
            subprocess.run([sys.executable, "-B", script, *test_args], cwd=root, check=True)
        subprocess.run([sys.executable, "-B", "scripts/test_figures.py"], cwd=root, check=True)
        subprocess.run([sys.executable, "-B", "scripts/test_revision.py"], cwd=root, check=True)
        subprocess.run([sys.executable, "-B", "scripts/test_meaning.py"], cwd=root, check=True)
        subprocess.run([sys.executable, "-B", "scripts/test_alignment.py"], cwd=root, check=True)
        subprocess.run([sys.executable, "-B", "scripts/test_stars.py"], cwd=root, check=True)
        if (root / "corpus").is_dir():
            suites = (["corpus.test_release.PrivateScreenTest", "corpus.test_transfer"] if opts.paths_and_sizes
                      else ["corpus.test_release", "corpus.test_transfer", "corpus.test_corpus", "corpus.test_disciplines"])
            subprocess.run([sys.executable, "-B", "-m", "unittest", *suites], cwd=root, check=True)
        if opts.paths_and_sizes:
            print("Tested source files. Compared paths and sizes only. No byte-for-byte verification.")
        else:
            print("Runtime ZIP checked byte for byte and tested after extraction. / 运行包已逐字节核对并解压测试。")


if __name__ == "__main__":
    main()
