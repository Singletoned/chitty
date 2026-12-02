---
title: Pytest functions for plain `TestCase` tests, files `a`–`p`
status: done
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

- [x] `! rg -n '^class \w+\((unittest\.)?TestCase\)' tests -g 'test_[a-p]*.py'` succeeds (no matches).
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Mechanical conversion, file by file, in four parallel batches over disjoint files (`a`–`f`, `g`–`l`, `m`–`p` without `test_property_*`, `test_property_*`). Classes become module-level `test_*` functions; `self.assert*` becomes plain `assert` or `pytest.raises`; `setUp`/`addCleanup` become local fixtures (`tmp_path`, `monkeypatch`, yield fixtures); `self.subTest` becomes the `subtests` fixture; `TemporaryDirectory` becomes `tmp_path` where it is per-test. Keep each fixture in its own file unless several files need it. Commit per batch. Baseline: whole suite 1500 collected; the 49 files 273 collected.

## Notes

### 2026-12-02T21:40:24Z zesty-jade-newt

Baseline: `uv run pytest --collect-only -q tests | tail -1` gives 1500 tests collected; the 49 files in scope give 273. Decided: the earlier split request -> do it in one session as four batches of mechanical rewrites, because the human asked for the conversion to be implemented rather than split again.

### 2026-12-02T21:47:28Z zesty-jade-newt

Collection after: `uv run pytest --collect-only -q tests | tail -1` gives 1500 tests collected, same as the baseline; the 49 files give 273, same as before. `make check test`: 1500 passed, 837 subtests passed. Decided: `self.subTest` inside a Hypothesis test -> plain loop, not `subtests`, because a failure caught by `subtests` never reaches Hypothesis (`test_field_round_trips` in `tests/test_property_provisional.py`); no other `@given` test takes `subtests`.

### 2026-12-02T22:32:46Z mellow-fawn-quail

Reviewed: Conversion preserves the tests and their intent; the Hypothesis loop choice is sensible.
1: pass - `! rg -n '^class \w+\((unittest\.)?TestCase\)' tests -g 'test_[a-p]*.py'` exits 0.
2: pass - `make check` passes; `uv run pytest --collect-only -q tests | tail -1` reports 1500 tests, matching the recorded baseline. `make test` reports 1500 passed and 837 subtests passed.

## Summary

Converted every class inheriting `TestCase` directly in `tests/test_[a-p]*.py` (49 files) to module-level pytest functions, one commit per batch of files. Classes on `RepoTestCase`, `CliTestCase` and other bases stay for later tickets in `epic:pytest-style`. `setUp`/`addCleanup` became local fixtures (`root` in `test_git_saved_work.py` and `test_mutate.py`, `runner` in `test_guide_setup.py`); `self.subTest` became `subtests`; per-test temp dirs became `tmp_path` or `tmp_path_factory`. `tests/conftest.py` and `tests/support.py` are unchanged. Counts unchanged: 1500 in the suite, 273 in these files.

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
- 2026-12-02T21:40:22Z zesty-jade-newt: replaced notes; wrote the plan
- 2026-12-02T21:40:22Z zesty-jade-newt planning → doing
- 2026-12-02T21:40:24Z zesty-jade-newt: changed notes
- 2026-12-02T21:47:28Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T21:47:28Z zesty-jade-newt doing → review
- 2026-12-02T22:32:46Z mellow-fawn-quail: changed notes
- 2026-12-02T22:32:46Z mellow-fawn-quail review → done
