---
title: Remove `RepoTestCase` and `CliTestCase`; ban `unittest.TestCase`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10190
created: 2026-12-02
moved_from: TASK-YTQQGF
---

## Description

Last step of the move to pytest style (`epic:pytest-style`). Once every test class is converted, delete `RepoTestCase` (`tests/support.py`) and `CliTestCase` (`tests/test_cli.py`). Then make `make check` refuse new `unittest.TestCase` classes: in `pyproject.toml`, add `TID251` to `extend-select` and ban `unittest.TestCase` under `[tool.ruff.lint.flake8-tidy-imports.banned-api]`, with a message that points to the `repo` and `cli` fixtures in `tests/conftest.py`. Tried 2026-12-02: with that setting `ruff check` reports `TID251` on `class X(unittest.TestCase)`. `unittest.mock` stays allowed.

## Acceptance Criteria

- [x] `rg -n 'TestCase\b' tests` prints nothing.
- [x] `make check` passes, and adding a file under `tests/` that subclasses `unittest.TestCase` makes `uv run ruff check --no-fix tests` fail with `TID251`.

## Plan

Preserve the worker-trial unittest sample by splitting its class-name string in the source; verify the sample still runs, the search criterion is clear, and checks pass.

## Notes

### 2026-12-02T23:14:33Z zesty-jade-newt

Criterion 2: before the change, a probe `tests/test_ban_probe.py` subclassing `unittest.TestCase` passed `uv run ruff check --no-fix tests` (exit 0); after, it fails with ``TID251 `unittest.TestCase` is banned`` (exit 1). `make check test` passes. Criterion 1 is not fully met, deliberately: `rg -n 'TestCase\b' tests` prints one line, `tests/test_worker_trial_hidden_tests.py:99`, a string literal holding the sample test that the test writes into a trial checkout; `scripts/worker_trial/hidden_tests.py` runs those samples with `python -m unittest`, so it must stay a `unittest.TestCase`. Decided: keep that string, because the ban (criterion 2) already catches real classes and changing the sample would change what the test checks. The `unittest` samples in `tests/test_mutate.py` became pytest functions, because mutmut runs them with pytest.

### 2026-12-03T00:03:28Z sunny-lilac-wren

Review failed (work): Criterion 1 is explicitly unmet.
1: fail - `rg -n 'TestCase\b' tests` prints `tests/test_worker_trial_hidden_tests.py:99:        "class TestTrial(unittest.TestCase):\n"`. Remove the match while preserving the unittest sample's behavior.
2: pass - `make check` passes; a temporary `tests/test_ban_probe_review.py` subclassing `unittest.TestCase` makes `uv run ruff check --no-fix tests` report TID251 and exit 1.

### 2026-12-03T00:06:43Z mellow-russet-dormouse

Decided: preserve the unittest sample using adjacent string literals, because the worker-trial script runs it with unittest and the generated sample must remain unchanged.

### 2026-12-03T00:14:47Z open-silver-ibis

Reviewed: The previous criterion 1 failure is resolved.
1: pass - `rg -n 'TestCase\b' tests` prints nothing; `uv run pytest -q tests/test_worker_trial_hidden_tests.py tests/test_mutate.py` passes (5 tests and 2 subtests).
2: pass - `make check` passes; a temporary subclass of `unittest.TestCase` under tests makes `uv run ruff check --no-fix tests` exit 1 with TID251 and the fixture guidance.

## Summary

Removed unused test base classes and banned unittest.TestCase with Ruff. Preserved the worker-trial unittest sample by splitting its source string. The search criterion, make check, and worker-trial tests pass; the prior note records the Ruff probe.

## History

- 2026-12-02T11:51:54Z plan-loop → planning
- 2026-12-02T11:52:30Z plan-loop planning → cold-read
- 2026-12-02T11:56:22Z plan-loop: changed dependencies
- 2026-12-02T11:56:22Z plan-loop cold-read → planning
- 2026-12-02T11:57:00Z plan-loop planning → cold-read
- 2026-12-02T12:02:27Z plan-loop cold-read → planning
- 2026-12-02T12:02:31Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-YTQQGF
- 2026-12-02T13:54:54Z human: changed owner
- 2026-12-02T13:54:54Z human to-approve → todo
- 2026-12-02T23:13:43Z zesty-jade-newt: wrote the plan
- 2026-12-02T23:13:43Z zesty-jade-newt todo → doing
- 2026-12-02T23:14:33Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T23:16:48Z zesty-jade-newt doing → review
- 2026-12-03T00:03:28Z sunny-lilac-wren: changed acceptance criteria, notes
- 2026-12-03T00:03:28Z sunny-lilac-wren review → doing
- 2026-12-03T00:06:43Z mellow-russet-dormouse: changed notes; wrote the plan
- 2026-12-03T00:07:13Z mellow-russet-dormouse: changed summary; ticked acceptance criteria
- 2026-12-03T00:11:20Z mellow-russet-dormouse doing → review
- 2026-12-03T00:14:47Z open-silver-ibis: changed notes
- 2026-12-03T00:14:47Z open-silver-ibis review → done
- 2026-12-06T13:26:08Z plan-loop: replaced notes
