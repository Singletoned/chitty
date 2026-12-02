---
title: Pytest functions for `RepoTestCase` tests, files `a`–`m`
status: todo
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10187
created: 2026-12-02
moved_from: TASK-EAW2GZ
---

## Description

Convert the test classes built on `RepoTestCase` in files `tests/test_[a-m]*.py` (about 3,800 lines) to use the `repo` fixture: those that inherit it directly, and those that inherit `GuideWorkflowTestCase` (`tests/test_guide_workflow.py`), which you remove. `RepoTestCase` itself stays until the last ticket in the epic.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [ ] `! rg -n '^class \w+\((RepoTestCase|GuideWorkflowTestCase)\)' tests -g 'test_[a-m]*.py' -g '!test_cli.py'` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## History

- 2026-12-02T11:51:31Z plan-loop → planning
- 2026-12-02T11:52:16Z plan-loop planning → cold-read
- 2026-12-02T11:55:38Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:55:38Z plan-loop cold-read → planning
- 2026-12-02T11:56:40Z plan-loop planning → cold-read
- 2026-12-02T12:01:42Z plan-loop cold-read → planning
- 2026-12-02T12:01:45Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-EAW2GZ
- 2026-12-02T13:52:42Z human: changed owner
- 2026-12-02T13:52:42Z human to-approve → todo
