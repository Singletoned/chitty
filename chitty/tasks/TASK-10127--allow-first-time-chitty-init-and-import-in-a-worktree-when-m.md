---
title: Allow first-time `chitty init` and `import` in a worktree when `main` has no Chitty config
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

Decided with the person, 2026-11-28: when the main checkout has no Chitty config yet, first-time setup may happen in a linked worktree, so a project's migration to Chitty can be done on a `plan/` branch like any other change.

Evidence (sump, 2026-11-27, reproduced 2026-11-28): `chitty init` in a `plan/` worktree refuses ("cannot run in linked worktree"). With `chitty.toml` committed there by hand, `chitty import backlog-md` fails with `no Chitty configuration in <main checkout>`, because `Repo._main_branch` (`src/chitty/store.py`) reads `main_branch` from the main checkout's config.

Change, using `config_source(git.main_checkout(root)) is None` as the test for "main has no config":

- `init_repo` (`src/chitty/store.py`) refuses a linked worktree only when the main checkout has a Chitty config.
- In that case `init_repo` records the main checkout's current branch (`git.current_branch(git.main_checkout(directory))`) as the branch it compares with, never the worktree's branch: today it writes `main_branch = "<current branch>"` whenever that is not `main` (the `main_branch` handling in `init_repo`), which here would record `plan/setup`.
- `Repo._main_branch` reads the worktree's own config when the main checkout has none.

Out of scope: worktrees when `main` already has a config (unchanged: setup belongs on `main`); `chitty run` before the config reaches `main`.

## Acceptance Criteria

- [x] New tests in `tests/test_init_workflow.py`, using `CliTestCase` (`tests/test_cli.py`) with its `chitty.toml` deleted before the first commit on `main`: `chitty init` in a linked `plan/setup` worktree exits 0, writes `chitty.toml` and the guide files there with no `main_branch = "plan/setup"` line, and the main checkout gains no files. After a `chitty.toml` is committed on `main`, `chitty init` in a new linked worktree still refuses with `cannot run in linked worktree`. Both fail today.
- [x] New test in `tests/test_import_backlog.py`, using `CliTestCase` in the same set-up: after `chitty init` and a commit in the worktree, `chitty import backlog-md` there converts a `backlog/` ticket instead of failing with `no Chitty configuration in <main checkout>`. Fails today.
- [x] Regression tests: `tests/test_init_workflow.py`, `tests/test_import_backlog.py` and `tests/test_planning_worktrees.py` pass.

## Plan

Add linked-worktree CLI regression tests for first-time setup, configured-main refusal and backlog import; confirm the new bug tests fail before changing setup and main-branch configuration lookup. Then format, run the requested regression tests and full checks, and commit.

## Notes

Before the fix both new workflow tests failed at init with cannot run in linked worktree; after the init change alone, the import test failed with no Chitty configuration in the main checkout. Both pass with the complete fix.

Reviewed: First-time worktree setup and import meet the criteria.
1: pass - New init tests pass; running `pytest -q tests/test_init_workflow.py::TestFirstTimeWorktreeInit` with branch tests and merge-base code fails both tests with `cannot run in linked worktree`. The configured-main refusal is also checked after setup.
2: pass - The import test passes; with merge-base code it fails at init, and with only the init fix applied `pytest -q tests/test_import_backlog.py::TestWorktreeImport` fails with `no Chitty configuration`.
3: pass - `.venv/bin/pytest -q tests/test_init_workflow.py tests/test_import_backlog.py tests/test_planning_worktrees.py`: 35 passed, 12 subtests passed.

## Summary

First-time init now works in a linked worktree only when the main checkout has no Chitty config, records the main checkout branch, and uses the worktree config for import in that case. Verified the requested regression suites and make check (1413 passed).

## History

- 2026-11-28T13:02:09Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:09Z mellow-pearl-adder: changed notes
- 2026-11-28T20:23:50Z mellow-pearl-adder backlog → planning
- 2026-11-28T20:23:51Z mellow-pearl-adder: replaced notes; changed title, labels, description, acceptance criteria
- 2026-11-28T20:23:51Z mellow-pearl-adder planning → cold-read
- 2026-11-28T20:25:11Z mellow-pearl-adder cold-read → planning
- 2026-11-28T20:25:13Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T20:25:13Z mellow-pearl-adder planning → todo
- 2026-11-28T20:37:41Z tidy-teal-urchin todo → doing
- 2026-11-28T20:39:46Z tidy-teal-urchin: wrote the plan
- 2026-11-28T20:43:08Z tidy-teal-urchin: changed notes, summary; ticked acceptance criteria
- 2026-11-28T20:45:04Z tidy-teal-urchin doing → review
- 2026-11-28T20:49:21Z friendly-dusky-kestrel: changed notes
- 2026-11-28T20:49:21Z friendly-dusky-kestrel review → done
