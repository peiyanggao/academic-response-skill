"""Check an isolated copy of the tracked sources. Uses Git and Python's standard library. / 用 Git 和 Python 标准库检查已跟踪源码的隔离副本。"""
import argparse
import hashlib
import json
import os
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
# Reserved IDs from the two original holdouts and the paired follow-up trial. / 两个初始留出集与配对追问试验的保留编号。
HOLDOUT = re.compile(r"(?<![A-Za-z0-9])[TVFS]0[1-8](?![A-Za-z0-9])")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def copy_inputs(dest, staged):
    """Exclude local datasets even on a machine that has the complete research tree. / 即使本机有完整研究目录，也排除本地数据集。"""
    files = {}
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if not entry:
            continue
        meta, name = entry.split("\t", 1)
        mode, obj, stage = meta.split()
        require(mode in ("100644", "100755") and stage == "0", f"Not a regular file / 非常规文件: {name}")
        files[name] = obj
    if not staged:
        for name in git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"):
            if name:
                files.setdefault(name, None)
    require(files, "No project files / 没有项目文件")
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=ROOT,
        input=b"".join(name.encode() + b"\0" for name in files), stdout=subprocess.PIPE
    )
    require(ignored.returncode == 1, f"Check .gitignore and tracked paths / 检查 .gitignore 与跟踪路径: {ignored.stdout.decode()}")
    for name, obj in files.items():
        source = ROOT / name
        require(not any(name.startswith(d + "/") for d in LOCAL_DIRS), f"Local data / 本地资料: {name}")
        require(name in (".gitignore", ".gitattributes") or
                source.suffix in (".md", ".py", ".yml", ".yaml") or name == "knowledge/cases.json",
                f"Unexpected file type / 非预期文件类型: {name}")
        if staged:
            data = git("cat-file", "blob", obj)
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


def check_languages(root):
    for md in root.rglob("*.md"):
        name = md.relative_to(root).as_posix()
        body = md.read_text(encoding="utf-8")
        if name == ".github/pull_request_template.md":
            for line in body.splitlines():
                if line.startswith(("## ", "- ")):
                    require_bilingual(line, name)
            require_bilingual(body, name)
            continue
        title = re.search(r"^# (.+)$", body, re.M)
        require(title, f"Missing title / 缺少标题: {name}")
        require_bilingual(title[1], name)
        if name == "academic-response/references/sources.md":
            # This generated table shares page numbers across languages.
            # 此表由脚本生成，中英文共用页码。
            for row in body.splitlines():
                if row.startswith("| D"):
                    require_bilingual(row.split("|")[1], name)
            continue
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
            return (len(section.strip().split("\n\n")), section.count("\n### "),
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
                require_bilingual(label, f"{name} {key}")
                if key == "default_prompt":
                    require("$academic-response" in label, "Wrong skill in prompt / 默认提示中的技能名不符")
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        pr = payload["pull_request"]
        require_bilingual(pr["title"], "PR title / 拉取请求标题")
        require_bilingual(pr["body"] or "", "PR body / 拉取请求正文")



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
            if unquote(url.fragment) in ("english", "中文"):
                heading = "## English" if url.fragment == "english" else "## 中文"
                require(heading in path.read_text(encoding="utf-8").splitlines(), link)
            if url.fragment.startswith("issue-"):
                require(f'id="{url.fragment}"' in path.read_text(encoding="utf-8"), link)
            count += 1
    return count


def check_archive(root, archive):
    """Verify the actual distribution against the isolated checkout, not the builder's file list. / 用隔离副本逐项核对实际打包文件。"""
    expected = {p.relative_to(root).as_posix() for p in (root / "academic-response").rglob("*")
                if p.is_file()}
    with ZipFile(archive) as package:
        require(sorted(package.namelist()) == sorted(expected), "Missing, repeated or extra runtime files / 运行文件缺失、重复或多余")
        for name in expected:
            require(package.read(name) == (root / name).read_bytes(), f"Different bytes in / 文件内容不同 {name}")

    # Failed builds must preserve the ZIP. / 在临时副本中确认构建失败时原包保持不变。
    original = archive.read_bytes()
    trials = (("followups.md", b"\nD99.1\n", "Unknown follow-up case"),
              ("decision.md", b"\nD99.1\n", "Unknown decision case"),
              ("decision.md", b"\n", "Choose a new path"))
    for name, suffix, reason in trials:
        guide = root / "academic-response/references" / name
        content = guide.read_bytes()
        try:
            guide.write_bytes(content + suffix)
            build = subprocess.run([sys.executable, "-B", "scripts/build_skill.py", "--zip", str(archive)],
                                   cwd=root, capture_output=True, text=True)
            require(build.returncode != 0 and reason in build.stderr, f"Expected rejection / 预期构建应被拒绝: {reason}")
            require(archive.read_bytes() == original, "Rejected build changed existing ZIP / 失败的构建改动了原 ZIP")
        finally:
            guide.write_bytes(content)
    print(f"Verified {len(expected)} packaged files and {len(trials)} rejected builds. / "
          f"已检查 {len(expected)} 个打包文件和 {len(trials)} 次构建拒绝。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Use only the Git index, ignoring unstaged edits / 仅读取 Git 暂存区")
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        n = copy_inputs(root, opts.staged)
        check_languages(root)
        links = check_links(root)
        print(f"Checked {n} source files and {links} local links. / 已检查 {n} 个源文件和 {links} 个本地链接。", flush=True)
        for command in (["knowledge/build.py", "--check"],
                        ["scripts/build_skill.py", "--zip", "dist/academic-response.zip"]):
            subprocess.run([sys.executable, "-B", *command], cwd=root, check=True)
        archive = root / "dist/academic-response.zip"
        check_archive(root, archive)
        subprocess.run([sys.executable, "-B", "scripts/test_runtime.py", str(archive)],
                       cwd=root, check=True)
        print("ZIP SHA-256", hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
