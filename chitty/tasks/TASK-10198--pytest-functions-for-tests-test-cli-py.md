---
title: Pytest functions for `tests/test_cli.py`
status: todo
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

- [ ] `rg -n '^class ' tests/test_cli.py` prints only `class CliTestCase(RepoTestCase):`.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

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
