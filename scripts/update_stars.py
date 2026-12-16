"""Preview the README star chart locally or publish it from GitHub Actions."""
import argparse
import base64
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
from xml.etree import ElementTree

REPO = "peiyanggao/academic-response-skill"
CHART_PATH = "docs/stars.svg"
TARGET = Path(__file__).resolve().parents[1] / CHART_PATH
API = ["gh", "api", "--hostname", "github.com"]


def chart(start, end, stars):
    """Plot surviving stars by UTC day, including days with no activity."""
    counts = Counter(stars)
    if start > end or any(d < start or d > end for d in counts):
        raise ValueError("Inconsistent dates in GitHub response")
    total = sum(counts.values())
    span = (end - start).days
    interval = max(1, (total + 3) // 4)
    unit = 10 ** (len(str(interval)) - 1)
    tick = next(i * unit for i in (1, 2, 5, 10) if i * unit >= interval)
    top = max(1, (total + tick - 1) // tick) * tick
    left, right, baseline = 76, 758, 184

    def x(day):
        return round(left + (right - left) * (day - start).days / span, 2) if span else (left + right) // 2

    def y(value):
        return round(baseline - 104 * value / top, 2)

    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 808 236" width="808" height="236" role="img" aria-labelledby="title desc" data-as-of="{end}" data-stars="{total}">
  <title id="title">GitHub Stars · {total:,}</title>
  <desc id="desc">Current stars by date added, {start} to {end} UTC. Removed stars are excluded.</desc>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: #57606a; font-size: 16px }}
    .panel {{ fill: #ffffff; stroke: #d1d9e0 }}
    .metric {{ fill: #1f2328; font-weight: 650; font-size: 25px }}
    .grid {{ stroke: #d8dee4; stroke-dasharray: 4 5 }}
    .series {{ stroke: #0969da; stroke-width: 3; stroke-linejoin: round; fill: none }}
    .dot {{ stroke: #0969da; stroke-width: 3; fill: #fff }}
    @media (prefers-color-scheme: dark) {{
      text {{ fill: #b1bac4 }} .metric {{ fill: #f0f6fc }}
      .panel {{ fill: #0d1117; stroke: #3d444d }} .grid {{ stroke: #30363d }}
      .series, .dot {{ stroke: #58a6ff }} .dot {{ fill: #0d1117 }}
    }}
  </style>
  <rect class="panel" x=".5" y=".5" width="807" height="235" rx="12"/>
  <path d="M40 21 L44 30 L54 31 L46.5 38 L49 48 L40 43 L31 48 L33.5 38 L26 31 L36 30 Z" fill="#eab63d" stroke="#ad7905" stroke-linejoin="round"/>
  <text class="metric" x="67" y="44">{total:,} {"Star" if total == 1 else "Stars"}</text>
  <text text-anchor="end" x="776" y="42">{end} UTC</text>''']
    for value in range(0, top + 1, tick):
        svg.append(f'  <path class="grid" d="M{left} {y(value)}H{right}"/>')
        svg.append(f'  <text x="{left - 16}" y="{y(value) + 5}" text-anchor="end">{value:,}</text>')
    fmt = "%Y-%m" if span > 365 else "%m-%d"
    n = min(span, 4)
    for i in range(n + 1):
        d = start + timedelta(days=round(i * span / max(n, 1)))
        svg.append(f'  <text x="{x(d)}" y="217" text-anchor="middle">{d:{fmt}}</text>')
    value = counts[start]
    line = f"M{x(start)} {y(value)}"
    for day in sorted(d for d in counts if d > start):
        value += counts[day]
        line += f" H{x(day)} V{y(value)}"
    svg.append(f'  <path class="series" d="{line} H{x(end)}"/>')
    days = [start + timedelta(days=i) for i in range(span + 1)] if span < 10 else [end]
    for d in days:
        v = sum(count for day, count in counts.items() if day <= d)
        svg.append(f'  <circle class="dot" cx="{x(d)}" cy="{y(v)}" r="5"/>')
    return "\n".join([*svg, "</svg>", ""])


def current_snapshot(day, count):
    """Skip redundant publications after a successful refresh on the same UTC day."""
    try:
        svg = ElementTree.parse(TARGET).getroot()
    except (FileNotFoundError, ElementTree.ParseError):
        return False
    return svg.get("data-as-of") == day.isoformat() and svg.get("data-stars") == str(count)


def publish_chart(output, day):
    # The expected branch tip makes the write atomic if another push wins the race.
    change = {
        "branch": {"repositoryNameWithOwner": REPO, "branchName": "main"},
        "expectedHeadOid": os.environ["GITHUB_SHA"],
        "message": {"headline": f"Refresh the GitHub Stars chart for {day}"},
        "fileChanges": {"additions": [{
            "path": CHART_PATH,
            "contents": base64.b64encode(output.encode("utf-8")).decode("ascii"),
        }]},
    }
    request = {
        "query": """mutation($input: CreateCommitOnBranchInput!) {
          createCommitOnBranch(input: $input) { commit { url } }
        }""",
        "variables": {"input": change},
    }
    result = subprocess.check_output(
        [*API, "graphql", "--input", "-"], input=json.dumps(request), text=True
    )
    print("Published", json.loads(result)["data"]["createCommitOnBranch"]["commit"]["url"])


def refresh(*, publish=False):
    if publish and not (
        os.getenv("GITHUB_ACTIONS") == "true"
        and os.getenv("GITHUB_REPOSITORY") == REPO
        and os.getenv("GITHUB_REF") == "refs/heads/main"
        and os.getenv("GITHUB_EVENT_NAME") in {"schedule", "workflow_dispatch"}
        and os.getenv("GITHUB_SHA") and os.getenv("GH_TOKEN")
    ):
        raise RuntimeError("Publishing requires a scheduled or manual run on the repository's main branch.")
    repo = "repos/" + REPO
    meta = subprocess.check_output([*API, repo, "--jq", "[.created_at, .stargazers_count] | @tsv"], text=True)
    created, count = meta.strip().split("\t")
    today = datetime.now(timezone.utc).date()
    print(f"{REPO} · {count} stars · {today} UTC")
    if publish and current_snapshot(today, int(count)):
        print("Chart already up to date. Skipping commit.")
        return
    timestamps = subprocess.check_output(
        [*API, "--paginate", "-H", "Accept: application/vnd.github.star+json",
         repo + "/stargazers?per_page=100", "--jq", ".[].starred_at"], text=True
    ).splitlines()
    if len(timestamps) != int(count):
        raise ValueError("The star count changed during the request. Refresh again.")
    output = chart(date.fromisoformat(created[:10]), today, [date.fromisoformat(t[:10]) for t in timestamps])
    if publish:
        publish_chart(output, today)
    else:
        TARGET.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Publish just the chart from GitHub Actions")
    refresh(publish=parser.parse_args().publish)
