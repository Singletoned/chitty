---
title: Pytest functions for plain `TestCase` tests, files `q`–`z`
status: todo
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

- [ ] `rg -n '^class \w+\((unittest\.)?TestCase\)' tests` prints only `RepoTestCase` in `tests/support.py`.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## History

- 2026-12-02T11:55:35Z plan-loop → planning
- 2026-12-02T11:56:35Z plan-loop planning → cold-read
- 2026-12-02T12:01:33Z plan-loop cold-read → planning
- 2026-12-02T12:01:35Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-BMRGDX
- 2026-12-02T13:52:20Z human: changed owner
- 2026-12-02T13:52:20Z human to-approve → todo
