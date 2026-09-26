# Copyright (c) 2026, iabodysa

from __future__ import annotations

import contextlib
import importlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
benchx = importlib.import_module("benchx")

LANE = "lane-pmo-push.localhost"


def target(env: str = "dev", site: str = "apex.localhost", allow: bool = False) -> "benchx.Target":
    home = Path(tempfile.mkdtemp())
    (home / "sites").mkdir()
    return benchx.Target({
        "target": {"kind": "local", "env": env, "bench": str(home), "site": site},
        "output": {"log_dir": str(home / "logs")},
        "safety": {"allow_destructive": allow},
    }, home / ".benchx.toml")


def verdict(t, args: list[str]) -> str | None:
    verb = benchx.verb_of(args)
    return t.fan_out(args, verb) or t.refusal(verb, "", t.reached_site(args, verb))


class RunTestsOnLaneOnly(unittest.TestCase):
    def test_dev_runs_it_on_one_named_or_declared_lane_site(self) -> None:
        self.assertIsNone(verdict(target(), ["--site", LANE, "run-tests", "--app", "pmo"]))
        self.assertIsNone(verdict(target(), [f"--site={LANE}", "run-tests"]))
        self.assertIsNone(verdict(target(site=LANE), ["run-tests", "--app", "pmo"]))

    def test_every_other_site_stays_refused_on_dev(self) -> None:
        for args in (["run-tests", "--app", "pmo"],
                     ["--site", "ci.localhost", "run-tests"],
                     ["--site", "pmo.localhost", "run-tests"],
                     ["--site", "all", "run-tests"],
                     ["--site", LANE, "--site", "apex.localhost", "run-tests"],
                     ["--site", "lane-x.localhost.evil", "run-tests"],
                     ["run-tests", "--site"]):
            with self.subTest(args=args):
                self.assertIsNotNone(verdict(target(), args))
        self.assertIsNotNone(verdict(target(site=""), ["run-tests"]))

    def test_staging_and_production_refuse_it_even_on_a_lane(self) -> None:
        for env in ("staging", "production"):
            with self.subTest(env=env):
                self.assertIsNotNone(verdict(target(env=env, site=LANE), ["run-tests"]))

    def test_the_lane_opening_is_run_tests_alone(self) -> None:
        for verb in ("migrate", "run-parallel-tests", "drop-site", "execute", "reinstall"):
            with self.subTest(verb=verb):
                self.assertIsNotNone(verdict(target(), ["--site", LANE, verb]))

    def test_run_executes_on_a_lane_and_refuses_apex_without_a_subprocess(self) -> None:
        calls = []

        def fake(command, **_):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="Ran 3 tests\n\nOK\n", stderr="")

        with mock.patch.object(benchx.subprocess, "run", fake), contextlib.redirect_stdout(io.StringIO()) as out:
            refused = benchx.run(target(), ["run-tests", "--app", "pmo"])
            ran = benchx.run(target(site=LANE), ["run-tests", "--app", "pmo"])
        self.assertEqual(refused, benchx.EXIT_REFUSED)
        self.assertEqual(ran, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:3], ["bench", "--site", LANE])
        self.assertIn("REFUSED run-tests", out.getvalue())
        self.assertIn("lane-*.localhost", out.getvalue())

    def test_where_and_explain_report_the_lane_rule(self) -> None:
        self.assertIn("run-tests", target().blocked())
        self.assertNotIn("run-tests", target(site=LANE).blocked())
        self.assertIn("migrate", target(site=LANE).blocked())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            benchx.describe(target(site=LANE), "run-tests")
        text = out.getvalue()
        self.assertIn("lane   runs on dev against one lane-*.localhost site", text)
        self.assertIn("here   runs", text)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            benchx.describe(target(), "run-tests")
        self.assertIn("lane-*.localhost site only", out.getvalue())


if __name__ == "__main__":
    unittest.main()
