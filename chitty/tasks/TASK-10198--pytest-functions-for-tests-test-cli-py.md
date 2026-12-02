---
title: Pytest functions for `tests/test_cli.py`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10192
created: 2026-12-02
moved_from: TASK-ZVAMMY
---

## Description

Convert the 14 test classes in `tests/test_cli.py` (about 2,400 lines) that inherit `CliTestCase`. `CliTestCase` itself stays, because other files still import it, until the last ticket in the epic.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [x] `rg -n '^class ' tests/test_cli.py` prints only `class CliTestCase(RepoTestCase):`.
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

One sub-agent converts the 14 `CliTestCase` classes in `tests/test_cli.py` to functions on the `cli` fixture (`self.run_cli` -> `cli.run`), keeping `CliTestCase` for other files. Branched from `task-10192` (stacked chain, decided with the human). Baseline: 1500 tests collected.

## Notes

### 2026-12-02T23:03:47Z zesty-jade-newt

Baseline 1500 tests collected (131 in `tests/test_cli.py`); after 1500 (131), same test names. `rg -n '^class ' tests/test_cli.py` prints only `81:class CliTestCase(RepoTestCase):`. Multi-line string literals unchanged (checked with `ast`). Decided: the `TestCrossBranchWrites` state class -> `CrossBranch` in `tests/support.py`, because criterion 1 allows no other class in `tests/test_cli.py`. Decided: direct `os.environ` writes and bare `os.chdir` -> `monkeypatch`; `addCleanup(f, *args)` -> `request.addfinalizer(partial(f, *args))`.

### 2026-12-02T23:33:12Z friendly-ebony-urchin

Reviewed: conversion preserves the collected tests and their assertions.
1: pass - rg -n "^class " tests/test_cli.py reports only CliTestCase.
2: pass - make check passes; uv run pytest --collect-only -q tests reports 1500 tests, matching the recorded baseline; uv run pytest -q tests/test_cli.py passes 131 tests and 35 subtests.

## Summary

Converted the 14 `CliTestCase` classes in `tests/test_cli.py` to pytest functions on the `cli` fixture; `CliTestCase` stays for the other files. Class `setUp` methods became local fixtures (`import_repo`, `edit_path`, `cross`); the duplicate `git` helpers merged into `git_output`; `CrossBranch` moved to `tests/support.py`. `chitty.cli.cli` is imported as `command`. Branch is stacked on `task-10192`.

## History

- 2026-12-02T11:51:37Z plan-loop → planning
- 2026-12-02T11:52:23Z plan-loop planning → cold-read
- 2026-12-02T11:56:15Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:56:15Z plan-loop cold-read → planning
- 2026-12-02T11:57:07Z plan-loop planning → cold-read
- 2026-12-02T12:02:41Z plan-loop cold-read → planning
- 2026-12-02T12:02:44Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-ZVAMMY
- 2026-12-02T13:54:17Z human: changed owner
- 2026-12-02T13:54:17Z human to-approve → todo
- 2026-12-02T22:58:58Z zesty-jade-newt: wrote the plan
- 2026-12-02T22:58:58Z zesty-jade-newt todo → doing
- 2026-12-02T23:03:47Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T23:03:47Z zesty-jade-newt doing → review
- 2026-12-02T23:33:12Z friendly-ebony-urchin: changed notes
- 2026-12-02T23:33:12Z friendly-ebony-urchin review → done
