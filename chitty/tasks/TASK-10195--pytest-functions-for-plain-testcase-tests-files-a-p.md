---
title: Pytest functions for plain `TestCase` tests, files `a`–`p`
status: planning
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-498
created: 2026-12-02
moved_from: TASK-TXWSYZ
---

## Description

Convert the test classes that inherit `unittest.TestCase` or `TestCase` directly in files `tests/test_[a-p]*.py` (about 5,500 lines; `rg -n '^class \w+\((unittest\.)?TestCase\)' tests -g 'test_[a-p]*.py'` lists them). Most need no fixture beyond `tmp_path` or `monkeypatch`. `RepoTestCase` itself stays until the last ticket in the epic.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [ ] `! rg -n '^class \w+\((unittest\.)?TestCase\)' tests -g 'test_[a-p]*.py'` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Notes

### 2026-12-02T19:49:24Z tidy-hazel-urchin

This is too large for one safe work/review session: 66 direct TestCase classes across 49 files (5,680 lines including other content), with independent repository setup, subtests, and Hypothesis properties. For comparison, TASK-498 converted 11 related files in 1,412 lines. Split by independent file families into approximately 5–6 tickets: actor/config/edit; formatting/git/guides; IDs/import/model/priority; and two or more property-test groups, keeping shared setup families together. Each ticket should preserve its own collection count and run make check; the final ticket can verify the original no-matches criterion. Baseline before any changes: `uv run pytest --collect-only -q tests | tail -1` reported 1485 tests collected. No code was changed.

## History

- 2026-12-02T11:51:29Z plan-loop → planning
- 2026-12-02T11:52:12Z plan-loop planning → cold-read
- 2026-12-02T11:55:33Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:55:33Z plan-loop cold-read → planning
- 2026-12-02T11:56:57Z plan-loop planning → cold-read
- 2026-12-02T12:02:20Z plan-loop cold-read → planning
- 2026-12-02T12:02:24Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-TXWSYZ
- 2026-12-02T13:53:43Z human: changed owner
- 2026-12-02T13:53:43Z human to-approve → todo
- 2026-12-02T19:46:44Z tidy-hazel-urchin todo → doing
- 2026-12-02T19:49:24Z tidy-hazel-urchin: changed owner, notes
- 2026-12-02T19:49:24Z tidy-hazel-urchin doing → to-plan
- 2026-12-02T21:37:57Z zesty-jade-newt to-plan → planning
