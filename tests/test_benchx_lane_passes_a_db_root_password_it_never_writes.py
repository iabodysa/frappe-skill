# Copyright (c) 2026, iabodysa

from __future__ import annotations

import contextlib
import importlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
benchx = importlib.import_module("benchx")

ROOT = "r00t-sentinel-7731"
ADMIN = "admin-sentinel-5512"


class LaneDbRootPassword(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        (self.home / "bench" / "sites").mkdir(parents=True)
        self.logs = self.home / "logs"
        self.calls: list[list[str]] = []
        self.previous = Path.cwd()
        os.chdir(self.home)
        self.addCleanup(os.chdir, self.previous)
        self.target = benchx.Target({
            "target": {"kind": "local", "env": "dev", "bench": str(self.home / "bench"),
                       "site": "apex.localhost"},
            "output": {"log_dir": str(self.logs)},
        }, self.home / ".benchx.toml")
        self.target.admin_password = ADMIN

    def fake_execute(self, target, argv):
        self.calls.append(list(argv))
        transcript = f"bench {' '.join(argv)}\nMySQL root password: {argv[-1]}\n"
        return subprocess.CompletedProcess(argv, 0, stdout=transcript, stderr="")

    def run_lane(self, verb, argv, environ=None):
        out = io.StringIO()
        with mock.patch.object(benchx, "execute", self.fake_execute), \
                mock.patch.object(benchx, "site_exists", return_value=False), \
                mock.patch.object(benchx, "declared_apps", return_value=["frappe"]), \
                mock.patch.object(benchx, "trash_site", return_value=self.home / "trashed"), \
                mock.patch.dict(os.environ, environ or {}, clear=False), \
                contextlib.redirect_stdout(out):
            if environ is None:
                os.environ.pop(benchx.DB_ROOT_PASSWORD_ENV, None)
            code = verb(self.target, argv)
        return code, out.getvalue()

    def logged(self) -> str:
        return "\n".join(path.read_text(encoding="utf-8") for path in sorted(self.logs.glob("*.log")))

    def test_the_flag_reaches_new_site_argv_and_never_the_transcript_or_the_pin(self) -> None:
        code, printed = self.run_lane(benchx.lane_new, ["--name", "t", "--db-root-password", ROOT])
        self.assertEqual(code, 0)
        new_site = self.calls[-1]
        self.assertEqual(new_site[:2], ["new-site", "lane-t.localhost"])
        self.assertIn(ROOT, new_site)
        self.assertEqual(new_site[new_site.index("--db-root-password") + 1], ROOT)
        log = self.logged()
        self.assertTrue(log, "the lane run wrote no transcript, so the redaction check read nothing")
        self.assertIn("[redacted]", log)
        self.assertNotIn(ROOT, log)
        self.assertNotIn(ROOT, printed)
        pin = (self.home / benchx.CONFIG_NAME).read_text(encoding="utf-8")
        self.assertIn('site = "lane-t.localhost"', pin)
        self.assertNotIn(ROOT, pin)
        self.assertNotIn("root", pin.lower())

    def test_the_environment_variable_supplies_it_when_no_flag_is_given(self) -> None:
        code, _ = self.run_lane(benchx.lane_new, ["--name", "e"], {benchx.DB_ROOT_PASSWORD_ENV: ROOT})
        self.assertEqual(code, 0)
        self.assertIn(ROOT, self.calls[-1])

    def test_no_password_given_means_no_flag_in_argv(self) -> None:
        code, _ = self.run_lane(benchx.lane_new, ["--name", "n"])
        self.assertEqual(code, 0)
        self.assertNotIn("--db-root-password", self.calls[-1])

    def test_lane_drop_passes_it_to_drop_site_and_redacts_it(self) -> None:
        code, printed = self.run_lane(benchx.lane_drop, ["--name", "t"], {benchx.DB_ROOT_PASSWORD_ENV: ROOT})
        self.assertEqual(code, 0)
        drop = self.calls[-1]
        self.assertEqual(drop[:4], ["drop-site", "lane-t.localhost", "--force", "--no-backup"])
        self.assertEqual(drop[drop.index("--db-root-password") + 1], ROOT)
        log = self.logged()
        self.assertTrue(log)
        self.assertNotIn(ROOT, log)
        self.assertNotIn(ROOT, printed)


if __name__ == "__main__":
    unittest.main()
