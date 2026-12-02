---
title: Pytest functions for other `CliTestCase` tests, files `a`–`n`
status: todo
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

- [ ] `! rg -n '^class \w+\(CliTestCase\)' tests -g 'test_[a-n]*.py'` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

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
