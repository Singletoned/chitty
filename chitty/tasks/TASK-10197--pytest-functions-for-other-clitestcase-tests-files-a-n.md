---
title: Pytest functions for other `CliTestCase` tests, files `a`–`n`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10198
created: 2026-12-02
moved_from: TASK-Z8W94R
---

## Description

Convert the remaining test classes that inherit `CliTestCase` directly in files `tests/test_[a-n]*.py` other than `tests/test_cli.py` (about 7,000 lines; `rg -n '^class \w+\(CliTestCase\)' tests -g 'test_[a-n]*.py'` lists them).

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [x] `! rg -n '^class \w+\(CliTestCase\)' tests -g 'test_[a-n]*.py'` succeeds (no matches).
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Four parallel sub-agents over disjoint files (`tests/test_next.py` alone; then three batches of the other 31 files), one commit per batch, on the `cli` fixture. Started from `task-10192` while `task-10198` (only `tests/test_cli.py`) was in progress; rebased onto `task-10198` before review. Baseline: 1500 tests collected.

## Notes

### 2026-12-02T23:07:23Z zesty-jade-newt

Baseline 1500 tests collected; after 1500. Criterion 1 `rg` finds no matches. Multi-line string literals unchanged (checked with `ast` per batch). Rebased onto `task-10198` after converting. Decided: `tests/test_next.py` tests write `os.environ` about 30 times, some without restoring -> its `next_repo` fixture restores the whole environment with `patch.dict`, as `CliTestCase` did, rather than rewriting each write. Decided: `tests/test_command_timeout.py`, which borrowed `TestNext` helpers, now uses `NextRepo` from `tests/test_next.py` with a local `timeout_repo` fixture. Note: commit "Convert test_next.py CliTestCase tests" alone breaks collection of `tests/test_command_timeout.py`; the next commits fix it, and the branch lands as a whole.

### 2026-12-02T23:43:59Z calm-silver-badger

Reviewed: conversion preserves the tests.
1: pass - rg found no direct CliTestCase subclasses in the requested files.
2: pass - make check passes; collection reports 1500, matching the recorded baseline; make test reports 1500 passed and 837 subtests passed. In a temporary worktree, forcing next_action to ignore configured job order made test_configured_job_order_and_omitted_status fail with TASK-1 instead of TASK-2.

## Summary

Converted the remaining direct `CliTestCase` classes in `tests/test_[a-n]*.py` (32 files, excluding `tests/test_cli.py`) to pytest functions on the `cli` fixture, in four batches. Classes with `setUp` or helpers became `<Name>Repo(CliRepo)` dataclasses plus per-file fixtures; `unconfigured_worktree` now takes `(cli, request)`. Environment and cwd changes use `monkeypatch` or a restoring fixture. Branch is stacked on `task-10198`.

## History

- 2026-12-02T11:51:39Z plan-loop → planning
- 2026-12-02T11:52:27Z plan-loop planning → cold-read
- 2026-12-02T11:56:18Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:56:18Z plan-loop cold-read → planning
- 2026-12-02T11:57:03Z plan-loop planning → cold-read
- 2026-12-02T12:02:34Z plan-loop cold-read → planning
- 2026-12-02T12:02:38Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-Z8W94R
- 2026-12-02T13:54:06Z human: changed owner
- 2026-12-02T13:54:06Z human to-approve → todo
- 2026-12-02T22:59:24Z zesty-jade-newt: wrote the plan
- 2026-12-02T22:59:24Z zesty-jade-newt todo → doing
- 2026-12-02T23:07:23Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T23:07:23Z zesty-jade-newt doing → review
- 2026-12-02T23:43:59Z calm-silver-badger: changed notes
- 2026-12-02T23:43:59Z calm-silver-badger review → done
