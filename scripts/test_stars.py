"""Exercise README chart refreshes without a network connection or credentials."""
import base64
from contextlib import ExitStack, redirect_stdout
from datetime import date, datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import update_stars as stars


class StarChartTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name) / "stars.svg"
        self.day = date(2026, 12, 16)
        self.start = self.day - timedelta(days=2)
        self.meta = f"{self.start}T01:00:00Z\t"
        self.result = json.dumps({"data": {"createCommitOnBranch": {"commit": {"url": "example"}}}})
        env = dict(GITHUB_ACTIONS="true", GITHUB_REPOSITORY=stars.REPO, GITHUB_REF="refs/heads/main",
                   GITHUB_EVENT_NAME="schedule", GITHUB_SHA="branch-tip", GH_TOKEN="test")
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, env))
        stack.enter_context(patch.object(stars, "TARGET", self.target))
        stack.enter_context(redirect_stdout(io.StringIO()))
        clock = stack.enter_context(patch.object(stars, "datetime"))
        clock.now.return_value = datetime(2026, 12, 16, 13, 35, tzinfo=timezone.utc)
        self.api = stack.enter_context(patch.object(subprocess, "check_output"))

    def test_daily_publication_includes_only_aggregate_chart(self):
        self.api.side_effect = [self.meta + "2", f"{self.start}T10:30:00Z\n{self.day}T11:00:00Z", self.result]
        stars.refresh(publish=True)
        _, dates, write = self.api.call_args_list
        self.assertIn("--paginate", dates.args[0])
        self.assertEqual(dates.args[0][-1], ".[].starred_at")
        request = json.loads(write.kwargs["input"])["variables"]["input"]
        self.assertEqual(request["branch"], {"repositoryNameWithOwner": stars.REPO, "branchName": "main"})
        self.assertEqual(request["expectedHeadOid"], "branch-tip")
        self.assertEqual(list(request["fileChanges"]), ["additions"])
        item, = request["fileChanges"]["additions"]
        self.assertEqual(item["path"], "docs/stars.svg")
        svg = ElementTree.fromstring(base64.b64decode(item["contents"]))
        self.assertEqual(svg.get("data-as-of"), self.day.isoformat())
        self.assertEqual(svg.get("data-stars"), "2")
        self.assertFalse(self.target.exists())

    def test_no_second_commit_on_manual_rerun(self):
        self.target.write_text(stars.chart(self.start, self.day, []), encoding="utf-8")
        os.environ["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.api.side_effect = [self.meta + "0"]
        stars.refresh(publish=True)
        self.assertEqual(self.api.call_count, 1)

    def test_next_day_updates_even_at_zero(self):
        self.target.write_text(stars.chart(self.start, self.day - timedelta(days=1), []), encoding="utf-8")
        self.api.side_effect = [self.meta + "0", "", self.result]
        stars.refresh(publish=True)
        self.assertEqual(self.api.call_count, 3)

    def test_count_change_refreshes_same_day(self):
        self.target.write_text(stars.chart(self.start, self.day, [self.start]), encoding="utf-8")
        self.api.side_effect = [self.meta + "0", "", self.result]
        stars.refresh(publish=True)
        self.assertEqual(self.api.call_count, 3)

    def test_partial_response_never_publishes(self):
        self.api.side_effect = [self.meta + "2", f"{self.day}T10:00:00Z"]
        with self.assertRaises(ValueError):
            stars.refresh(publish=True)
        self.assertEqual(self.api.call_count, 2)

    def test_failed_write_does_not_force_or_retry(self):
        self.api.side_effect = [self.meta + "0", "", subprocess.CalledProcessError(1, "gh")]
        with self.assertRaises(subprocess.CalledProcessError):
            stars.refresh(publish=True)
        self.assertEqual(self.api.call_count, 3)

    def test_rejects_untrusted_contexts(self):
        for key, value in (("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_EVENT_NAME", "push"),
                           ("GITHUB_REF", "refs/heads/develop"), ("GITHUB_REPOSITORY", "another/fork"),
                           ("GITHUB_SHA", ""), ("GITHUB_ACTIONS", ""), ("GH_TOKEN", "")):
            with self.subTest(key=key, value=value), patch.dict(os.environ, {key: value}):
                with self.assertRaises(RuntimeError):
                    stars.refresh(publish=True)
        self.api.assert_not_called()

    def test_local_preview_never_publishes(self):
        self.api.side_effect = [self.meta + "0", ""]
        stars.refresh()
        self.assertTrue(stars.current_snapshot(self.day, 0))
        self.assertEqual(self.api.call_count, 2)


if __name__ == "__main__":
    unittest.main()
