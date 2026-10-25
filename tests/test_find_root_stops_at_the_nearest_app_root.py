# Copyright (c) 2026, iabodysa

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

from ctlkit import config


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "--quiet", str(path)], check=True)


class FindRootStopsAtTheNearestAppRoot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name).resolve() / "workspace"
        self.app_repo = self.workspace / "repos" / "afmco-public"
        (self.app_repo / "afmco" / "translations").mkdir(parents=True)
        (self.app_repo / "afmco" / "modules.txt").write_text("AFMCO\n", encoding="utf-8")
        self.workspace.mkdir(parents=True, exist_ok=True)
        (self.workspace / ".ctl.toml").write_text(
            '[project]\napp = "afmco"\napp_path = "work/afmco"\n', encoding="utf-8"
        )
        _git_init(self.app_repo)
        config._GIT_TOPLEVEL_CACHE.clear()

    def test_the_app_s_own_checkout_wins_over_the_parent_workspace_config(self):
        resolved = config.find_root(self.app_repo)
        self.assertEqual(resolved, self.app_repo)


if __name__ == "__main__":
    unittest.main()
