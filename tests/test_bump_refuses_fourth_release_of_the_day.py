# Copyright (c) 2026, iabodysa


import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
PIPES = TOOLS / "frappe_pipes.py"


def git(repo, *args, when=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    if when:
        env["GIT_COMMITTER_DATE"] = when
        env["GIT_AUTHOR_DATE"] = when
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def make_repo(today_count, yesterday_count=0):
    tmp = tempfile.TemporaryDirectory()
    repo = Path(tmp.name)
    (repo / "demoapp").mkdir()
    (repo / "demoapp" / "__init__.py").write_text('__version__ = "0.1.0"\n')
    (repo / "demoapp" / "modules.txt").write_text("Demo\n")
    (repo / "pyproject.toml").write_text('[project]\nname = "demoapp"\nversion = "0.1.0"\n')
    (repo / ".ctl.toml").write_text('app = "demoapp"\n')
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: start")
    now = datetime.now().astimezone()
    for index in range(yesterday_count):
        stamp = (now - timedelta(days=1, minutes=index)).isoformat()
        git(repo, "commit", "-q", "--allow-empty", "-m", f"chore: release 0.0.{index + 1}", when=stamp)
    for index in range(today_count):
        stamp = (now.replace(hour=0, minute=0, second=1) + timedelta(seconds=index)).isoformat()
        git(repo, "commit", "-q", "--allow-empty", "-m", f"chore: release 0.1.{index + 1}", when=stamp)
    (repo / "demoapp" / "feature.py").write_text("x = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: work")
    return tmp, repo


def bump(repo, evidence, *extra):
    env = dict(os.environ, FRAPPE_PIPES_OWNER_EVIDENCE=str(evidence))
    return subprocess.run(
        [sys.executable, str(PIPES), "bump", "9.9.9", "--root", str(repo), "--kind", "urgent",
         "--reason", "test", "--allow-bookkeeping", "test", *extra],
        capture_output=True, text=True, env=env,
    )


class ReleaseCapPerDay(unittest.TestCase):
    def setUp(self):
        self.evidence_dir = tempfile.TemporaryDirectory()
        Path(self.evidence_dir.name, "topic.md").write_text("quote id: cap-ok-1\n")

    def tearDown(self):
        self.evidence_dir.cleanup()

    def run_case(self, today, *extra, yesterday=0):
        tmp, repo = make_repo(today, yesterday)
        self.addCleanup(tmp.cleanup)
        return bump(repo, self.evidence_dir.name, *extra)

    def test_three_today_exits_two_naming_count_cap_and_fix(self):
        result = self.run_case(3)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("3 releases already cut today", result.stderr)
        self.assertIn("cap is 3", result.stderr)
        self.assertIn("fold", result.stderr)

    def test_two_today_is_allowed(self):
        result = self.run_case(2)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_three_today_with_a_valid_owner_quote_is_allowed_and_names_it(self):
        result = self.run_case(3, "--owner-quote", "cap-ok-1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cap-ok-1", result.stdout)

    def test_three_today_with_an_unknown_owner_quote_exits_two(self):
        result = self.run_case(3, "--owner-quote", "no-such-id")
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_releases_dated_yesterday_do_not_count(self):
        result = self.run_case(2, yesterday=5)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_repo_cap_of_one_refuses_after_one(self):
        tmp, repo = make_repo(1)
        self.addCleanup(tmp.cleanup)
        (repo / ".ctl.toml").write_text('app = "demoapp"\nrelease_cap_per_day = 1\n')
        result = bump(repo, self.evidence_dir.name)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("cap is 1", result.stderr)


if __name__ == "__main__":
    unittest.main()
