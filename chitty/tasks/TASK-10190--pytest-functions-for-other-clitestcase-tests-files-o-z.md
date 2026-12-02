---
title: Pytest functions for other `CliTestCase` tests, files `o`–`z`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10197
created: 2026-12-02
moved_from: TASK-EJM2R2
---

## Description

Convert the remaining test classes that inherit `CliTestCase` directly in files `tests/test_[o-z]*.py` (about 5,900 lines; `rg -n '^class \w+\(CliTestCase\)' tests` lists them). `tests/test_renumber_provisional.py` also calls `CliTestCase().run_cli` outside a class; use the `cli` fixture there too.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [x] `! rg -n '^class \w+\(CliTestCase\)|CliTestCase\(\)' tests` succeeds (no matches).
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Four parallel sub-agents over disjoint files (keeping `tests/test_ticket_ids.py` with the files that borrow its helpers, and `tests/test_renumber.py` with `tests/test_renumber_provisional.py`), one commit per batch, on the `cli` fixture. `CliTestCase().run_cli` in `tests/test_renumber_provisional.py` becomes a `cli`-based call. Branched from `task-10197` (stacked chain, decided with the human). Baseline: 1500 tests collected.

## Notes

### 2026-12-02T23:13:21Z zesty-jade-newt

Baseline 1500 tests collected; after 1500. Criterion 1 `rg` finds no matches. Multi-line string literals unchanged (checked with `ast` per batch). Decided: `CliTestCase().run_cli` in `tests/test_renumber_provisional.py` -> module function `run_cli`, which invokes the CLI and checks the exit code like the old method; every caller runs inside the `cli` fixture. Decided: `wrapped_git` (borrowed from `TestTicketIds`) moved to `tests/support.py`.

### 2026-12-02T23:54:38Z able-quartz-otter

Reviewed: pytest conversion preserves the collected suite; full test run passes.
1: pass - `! rg -n '^class \w+\(CliTestCase\)|CliTestCase\(\)' tests` succeeds with no matches.
2: pass - `make check` passes; `uv run pytest --collect-only -q tests | tail -1` reports 1500, matching the recorded baseline. `make test` reports 1500 passed and 837 subtests passed.

## Summary

Converted the remaining direct `CliTestCase` classes in `tests/test_[o-z]*.py` (31 files) to pytest functions on the `cli` fixture, in four batches, and removed every `CliTestCase()` use. Helpers borrowed from `TestTicketIds` and `TestSourceCopy` now come from `tests/support.py` or `tests/test_source_copy.py`. Classes with `setUp` became per-file fixtures; environment and cwd changes use `monkeypatch` or restoring fixtures. Branch is stacked on `task-10197`.

## History

- 2026-12-02T11:56:20Z plan-loop → planning
- 2026-12-02T11:56:42Z plan-loop planning → cold-read
- 2026-12-02T12:01:47Z plan-loop cold-read → planning
- 2026-12-02T12:01:50Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-EJM2R2
- 2026-12-02T13:52:51Z human: changed owner
- 2026-12-02T13:52:51Z human to-approve → todo
- 2026-12-02T23:07:39Z zesty-jade-newt: wrote the plan
- 2026-12-02T23:07:39Z zesty-jade-newt todo → doing
- 2026-12-02T23:13:21Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T23:13:21Z zesty-jade-newt doing → review
- 2026-12-02T23:54:38Z able-quartz-otter: changed notes
- 2026-12-02T23:54:38Z able-quartz-otter review → done
