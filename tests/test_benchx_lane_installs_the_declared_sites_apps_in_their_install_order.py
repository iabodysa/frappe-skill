# Copyright (c) 2026, iabodysa

from __future__ import annotations

import contextlib
import importlib
import io
import json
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

SITE = "rehearsal.localhost"
SITE_ORDER = ["frappe", "erpnext", "hrms", "lending", "ksa", "afmco"]
FETCH_ORDER = ["frappe", "ksa", "chat", "afmco", "erpnext", "hrms"]


class LaneAppOrder(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        sites = self.home / "bench" / "sites"
        sites.mkdir(parents=True)
        (sites / "apps.txt").write_text("\n".join(FETCH_ORDER) + "\n", encoding="utf-8")
        self.calls: list[list[str]] = []
        self.listing = json.dumps({SITE: SITE_ORDER})
        self.previous = Path.cwd()
        os.chdir(self.home)
        self.addCleanup(os.chdir, self.previous)
        self.target = benchx.Target({
            "target": {"kind": "local", "env": "dev", "bench": str(self.home / "bench"), "site": SITE},
            "output": {"log_dir": str(self.home / "logs")},
        }, self.home / ".benchx.toml")
        self.target.admin_password = "admin-sentinel"

    def fake_execute(self, target, argv):
        self.calls.append(list(argv))
        if "list-apps" in argv:
            return subprocess.CompletedProcess(argv, 0, stdout=self.listing, stderr="")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    def lane_new(self, argv):
        out = io.StringIO()
        with mock.patch.object(benchx, "execute", self.fake_execute), \
                mock.patch.object(benchx, "site_exists", return_value=False), \
                contextlib.redirect_stdout(out):
            code = benchx.lane_new(self.target, argv)
        return code, out.getvalue()

    def installed(self) -> list[str]:
        new_site = next(call for call in self.calls if call[:1] == ["new-site"])
        return [new_site[i + 1] for i, item in enumerate(new_site) if item == "--install-app"]

    def test_a_local_lane_installs_the_declared_sites_apps_in_their_row_order_not_apps_txt(self) -> None:
        code, _ = self.lane_new(["--name", "order"])
        self.assertEqual(code, benchx.EXIT_OK)
        self.assertEqual(self.installed(), SITE_ORDER)
        listing = next(call for call in self.calls if "list-apps" in call)
        self.assertEqual(listing, ["--site", SITE, "list-apps", "--format", "json"])

    def test_an_explicit_install_app_list_wins_over_the_declared_site(self) -> None:
        code, _ = self.lane_new(["--name", "explicit", "--install-app", "afmco"])
        self.assertEqual(code, benchx.EXIT_OK)
        self.assertEqual(self.installed(), ["afmco"])

    def test_a_lane_with_no_resolvable_app_list_is_refused_rather_than_built_from_frappe_alone(self) -> None:
        self.listing = "Traceback: site not found"
        code, printed = self.lane_new(["--name", "empty"])
        self.assertEqual(code, benchx.EXIT_REFUSED)
        self.assertIn("REFUSED :lane new", printed)
        self.assertFalse(any(call[:1] == ["new-site"] for call in self.calls))


if __name__ == "__main__":
    unittest.main()
