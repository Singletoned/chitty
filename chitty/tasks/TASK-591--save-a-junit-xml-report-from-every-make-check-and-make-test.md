---
title: Save a JUnit XML report from every `make check` and `make test` run
status: done
created: 2026-11-22
---

## Description

Decided with the person, 2026-11-22 and 2026-11-27: keep a history of how long each test takes, and whether it passed, across runs, so slow tests and tests that fail only sometimes show up in data. The suite runs under `pytest -n auto`, and `pytest --junitxml=<path>` already writes every test's `time` and outcome plus the run's `timestamp` (it creates missing parent directories and works with `pytest-xdist`), so no recorder code is needed: save one report per run. A report names `HEAD` even when the tree has uncommitted changes, and two runs in the same second at one commit overwrite each other; both are acceptable.

`Makefile`: add `--junitxml=<path>` to the `pytest` command of both `check` and `test`, keeping everything already on each line, where `<path>` is

`$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/<UTC time>-<tier>-<commit>.xml`

with `<UTC time>` from `date -u +%Y%m%dT%H%M%SZ`, `<tier>` `check` or `thorough` (matching `TEST_TIER` on that line), and `<commit>` from `git rev-parse --short HEAD`. Use `$$` for the shell substitutions; a Make variable shared by the two lines is fine. The git common directory is shared by every worktree, so all runs land in one directory in the main checkout's `.git`, outside any working tree (no `.gitignore` change). `scripts/check_linux.sh` makes its own repository in the container, so reports there are discarded with it.

`AGENTS.md`, in the bullet about `make check` and `make test`: add one sentence saying both save a JUnit XML report to `.git/chitty/test-runs/` in the main checkout.

Out of scope: summarising the reports (`TASK-592`) and pruning old ones.

No property or unit test: build configuration, checked by the commands in the criteria.

## Acceptance Criteria

- [x] `make -n check` and `make -n test` each show `--junitxml=` on their `pytest` command, with `chitty/test-runs/` and `-check-` (for `check`) or `-thorough-` (for `test`) in its path, and the options already on each line kept
- [x] In a worktree, note `git status --short`, run `make check`, then: `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/` (created if absent) holds a new file named `<UTC time>-check-<git rev-parse --short HEAD>.xml` from this run; its `<testcase>` count is at least the `N` in pytest's `N passed` summary; `git status --short` is unchanged; and `make check` passed. Record the file name in a note

## Plan

Add shell-expanded report paths to both pytest recipes, document the shared report location, and verify dry runs plus a full check and XML count in this worktree.

## Notes

Verification: make check passed with 1379 tests; report 20261128T000052Z-check-01a89b735.xml contains 1379 testcase elements, and git status was unchanged. Both make dry runs show the expected tier and report path.

Reviewed: implementation matches the requested shared JUnit report paths and documentation.
1: pass - `make -n check` and `make -n test` show the respective tier, shared report path, and existing pytest options.
2: pass - `git status --short` was empty before and after `make check`; check passed with 1379 tests, and `20261128T000730Z-check-1c04baf5a.xml` contains 1379 testcase elements in the shared Git directory.

## Summary

Both test recipes save timestamped JUnit reports in the shared Git directory; AGENTS.md documents the location. Verified dry runs and a full make check.

## History

- 2026-11-22T17:15:30Z plucky-umber-wren → planning
- 2026-11-27T08:25:57Z chitty planning → to-plan
- 2026-11-27T12:41:52Z youthful-ebony-adder: changed notes
- 2026-11-27T13:26:17Z youthful-ebony-adder to-plan → planning
- 2026-11-27T13:26:22Z youthful-ebony-adder: replaced notes; changed title, dependencies, description
- 2026-11-27T13:26:35Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T13:26:35Z youthful-ebony-adder planning → cold-read
- 2026-11-27T13:26:48Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T13:27:41Z youthful-ebony-adder: changed description, acceptance criteria
- 2026-11-27T13:27:41Z youthful-ebony-adder cold-read → todo
- 2026-11-27T23:58:28Z brisk-maroon-heron todo → doing
- 2026-11-28T00:00:33Z brisk-maroon-heron: wrote the plan
- 2026-11-28T00:02:50Z brisk-maroon-heron: changed notes, summary; ticked acceptance criteria
- 2026-11-28T00:04:35Z brisk-maroon-heron doing → review
- 2026-11-28T00:09:15Z kind-hazel-jay: changed notes
- 2026-11-28T00:09:15Z kind-hazel-jay review → done
