---
name: get-app
description: get_app restarts supervisor as a side effect through Bench.reload's default parameters, and it derives a missing --branch from the source repo's active branch rather than refusing when none is given.
triggers: ["get_app", "App.get_repo", "Bench.reload", "restart_supervisor_processes", "bench get-app", "bench get-app order of operations", "get-app restarted my running bench", "why did supervisor bounce during get-app", "a bench with no sites is somehow running web workers", "get-app left processes running against an empty bench", "bench get-app from a local path or bundle", "git clone --branch master failed with exit 128", "get-app cloned the wrong branch", "get-app picked a branch i never asked for", "the bundle only has a remote branch and get-app can't find it", "cloning a git bundle with no local branch"]
product: bench
---

# Get app

## paths

bench/app.py — get_app, App.__init__, App.get_repo
bench/bench.py — Bench.reload
bench/utils/bench.py — restart_supervisor_processes

## rules

MUST expect `bench get-app` to call `Bench.reload(_raise=False)` after fetching the app, and MUST expect that reload to restart supervisor groups even when `restart_supervisor_on_update` is unset in `common_site_config.json`; `Bench.reload`'s own `supervisor` parameter defaults to `True` and the call is `if supervisor or conf.get("restart_supervisor_on_update")`, so the config key never gates it.
MUST run `supervisorctl stop all`, or leave supervisord entirely unconfigured, on a fresh bench before its first `get-app`, when that bench must not start serving until every app is present and sites exist; `restart_supervisor_processes` restarts whichever of `<bench_name>-web:`, `<bench_name>-workers:`, `<bench_name>-processes:` or `frappe:` group `supervisorctl status` already lists for this bench's name, with no check for whether the bench has any sites.
MUST give `bench get-app <path-or-url> --branch <branch>` an explicit branch when the source is a local path or bundle, rather than relying on the default; when no branch is passed, `App.__init__` sets `self.tag = self.branch` from `self.git_repo.active_branch.name` of the SOURCE repo, and `App.get_repo` then runs `git clone --branch <tag> <source>`.
NEVER assume a bundle carrying only `refs/remotes/origin/<branch>` resolves its own name as the branch to clone. `evidence:production-run-2026-09-25` — a bundle with an unborn local HEAD had `git_repo.active_branch.name` resolve to `master`, and the following `git clone --branch master <path>` failed with exit 128 because no local `master` ref existed in that bundle.

## values

reload defaults: supervisor=True, systemd=(True and conf.restart_systemd_on_update)
restart target: whichever of `<bench_name>-web:`, `<bench_name>-workers:`, `<bench_name>-processes:`, `frappe:` supervisorctl status already lists
branch resolution when `--branch` is omitted: `git_repo.active_branch.name` of the source path

## how

`get-app` is not read-only against the running bench even before a single site exists on it: the
reload it runs at the end reaches supervisor by default, not only when the config asks for it. A
bench mid-cutover that already has a supervisor.conf registered under its name has its groups
bounced by an ordinary `get-app`, and nothing in the command's output calls that out as a restart.

Branch resolution follows the same pattern: omitting `--branch` is not "use whatever the remote
calls default", it is "read the active branch of the path I was given", and a path whose only
branch lives as a remote-tracking ref under a different name leaves that read pointing at a
branch that was never created locally.
