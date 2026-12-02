---
title: Pytest functions for plain `TestCase` tests, files `q`–`z`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10195
created: 2026-12-02
moved_from: TASK-BMRGDX
---

## Description

Convert the test classes that inherit `unittest.TestCase` or `TestCase` directly in files `tests/test_[q-z]*.py` (about 3,000 lines; `rg -n '^class \w+\((unittest\.)?TestCase\)' tests -g 'test_[q-z]*.py'` lists them). Most need no fixture beyond `tmp_path` or `monkeypatch`.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [x] `rg -n '^class \w+\((unittest\.)?TestCase\)' tests` prints only `RepoTestCase` in `tests/support.py`.
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Same mechanical conversion as TASK-10195, in three parallel batches over disjoint files (`test_[q-r]*`, `test_[s-t]*`, `test_[u-z]*`), one commit per batch. Branched from `task-10195` because this ticket waits on it and both touch only disjoint test files. Baseline: 1500 tests in the suite, 134 in the 21 files in scope.

## Notes

### 2026-12-02T21:54:02Z zesty-jade-newt

Baseline before editing: 1500 tests collected (134 in the 21 files in scope). After: 1500 (134). `rg -n '^class \w+\((unittest\.)?TestCase\)' tests` prints only `tests/support.py:98:class RepoTestCase(unittest.TestCase):`. `make check test`: 1500 passed, 837 subtests passed. No `@given` test takes `subtests`. Branched from `task-10195` (in review), which this ticket depends on; landing needs that one first.

### 2026-12-02T22:46:07Z mellow-jade-heron

Reviewed: conversion preserves the inspected tests; scratch fault injection replacing tree_hash.sh output made test_clean_tree_is_head_tree fail with AssertionError (1 failed).
1: pass - rg -n '^class \w+\((unittest\.)?TestCase\)' tests reports only tests/support.py:98 RepoTestCase.
2: pass - make check passes; uv run pytest --collect-only -q tests | tail -1 reports 1500, matching the recorded baseline. make test: 1500 passed, 837 subtests passed.

## Summary

Converted every class inheriting `TestCase` directly in `tests/test_[q-z]*.py` (21 files) to module-level pytest functions, one commit per batch. Classes with `setUp` became small helper dataclasses plus fixtures on `tmp_path` (`rebase_repo`, `retro_repo`, `release_repo` (two files), `script`, `data`, `trial`); `subTest` became `subtests` except in Hypothesis tests; per-test temp dirs became `tmp_path`, while Hypothesis tests still make one per example. Classes on `RepoTestCase` or `CliTestCase` stay for later tickets. Branch is stacked on `task-10195`.

## History

- 2026-12-02T11:55:35Z plan-loop → planning
- 2026-12-02T11:56:35Z plan-loop planning → cold-read
- 2026-12-02T12:01:33Z plan-loop cold-read → planning
- 2026-12-02T12:01:35Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-BMRGDX
- 2026-12-02T13:52:20Z human: changed owner
- 2026-12-02T13:52:20Z human to-approve → todo
- 2026-12-02T21:47:52Z zesty-jade-newt: wrote the plan
- 2026-12-02T21:47:52Z zesty-jade-newt todo → doing
- 2026-12-02T21:54:02Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T21:54:02Z zesty-jade-newt doing → review
- 2026-12-02T22:46:07Z mellow-jade-heron: changed notes
- 2026-12-02T22:46:07Z mellow-jade-heron review → done
