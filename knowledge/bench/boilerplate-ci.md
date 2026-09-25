---
name: boilerplate-ci
description: The GitHub Actions workflow bench make-app can scaffold opens with a "Find tests" step that greps the checked-out repo for "def test" and fails the whole job on no match, before Setup, Install or Run Tests ever execute.
triggers: ["boilerplate test", "make-app github workflow", "create github workflow", "_create_github_workflow_files", "github_workflow_template", "Find tests step", "why does my new app's CI fail immediately", "ci fails on find tests step before install", "bench make-app ci workflow fails with no tests"]
product: frappe
---

# Boilerplate CI

## paths

frappe/utils/boilerplate.py — _create_github_workflow_files, github_workflow_template

## rules

MUST expect the scaffolded "Server" workflow's first step, named "Find tests", to run `grep -rn "def test" > /dev/null` against the just-checked-out repository and fail the job outright when the app carries no function named starting `def test` anywhere in the tree.
MUST read that failure as unrelated to the real test run; it fires before Setup Python, Setup Node, Install or the actual `bench run-tests` step, so the job dies with no site built and no dependency installed.
MUST add at least one `def test...` function to the new app before pushing, when accepting "Create GitHub Workflow action for unittests" during `bench make-app`, or the very first CI run on that app fails on this step alone.

## how

`grep -rn` with no path operand searches the current directory recursively rather than reading stdin, so the step does check the real repository — it is not a no-op. But a brand-new app scaffolded with the CI option and no test file yet written has nothing for that grep to match, and grep exits 1 on no match, which GitHub Actions reads as the step — and therefore the job — failing, with none of the later, more informative steps having run yet.
