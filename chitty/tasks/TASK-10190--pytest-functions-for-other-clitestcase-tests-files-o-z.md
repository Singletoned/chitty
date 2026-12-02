---
title: Pytest functions for other `CliTestCase` tests, files `o`–`z`
status: todo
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

- [ ] `! rg -n '^class \w+\(CliTestCase\)|CliTestCase\(\)' tests` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## History

- 2026-12-02T11:56:20Z plan-loop → planning
- 2026-12-02T11:56:42Z plan-loop planning → cold-read
- 2026-12-02T12:01:47Z plan-loop cold-read → planning
- 2026-12-02T12:01:50Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-EJM2R2
- 2026-12-02T13:52:51Z human: changed owner
- 2026-12-02T13:52:51Z human to-approve → todo
