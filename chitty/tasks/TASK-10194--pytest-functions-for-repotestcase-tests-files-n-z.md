---
title: Pytest functions for `RepoTestCase` tests, files `n`–`z`
status: todo
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10189
created: 2026-12-02
moved_from: TASK-RDTCGA
---

## Description

Convert the test classes built on `RepoTestCase` in files `tests/test_[n-z]*.py` (about 4,500 lines) to use the `repo` fixture: those that inherit it directly, and those that inherit `StoreTestCase` (`tests/test_store.py`) or `PlanLoopCase` (`tests/test_plan_loop.py`), which you remove. `tests/test_check.py` also inherits `StoreTestCase`, so convert it here too.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [ ] `rg -n '^class \w+\((RepoTestCase|StoreTestCase|PlanLoopCase|GuideWorkflowTestCase)\)' tests` prints only `CliTestCase` in `tests/test_cli.py`.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## History

- 2026-12-02T11:55:40Z plan-loop → planning
- 2026-12-02T11:56:09Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:56:54Z plan-loop planning → cold-read
- 2026-12-02T12:02:13Z plan-loop cold-read → planning
- 2026-12-02T12:02:17Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-RDTCGA
- 2026-12-02T13:53:34Z human: changed owner
- 2026-12-02T13:53:34Z human to-approve → todo
