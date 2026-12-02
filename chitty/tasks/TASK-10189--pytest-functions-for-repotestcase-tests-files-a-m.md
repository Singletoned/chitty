---
title: Pytest functions for `RepoTestCase` tests, files `a`–`m`
status: done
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

- [x] `! rg -n '^class \w+\((RepoTestCase|GuideWorkflowTestCase)\)' tests -g 'test_[a-m]*.py' -g '!test_cli.py'` succeeds (no matches).
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Same approach as TASK-10195: parallel sub-agents over disjoint files, one commit per batch. `RepoTestCase` attributes map to the `repo` fixture (`self.tmp`/`self.root`/`self.config_home` -> `repo.tmp`/`repo.root`/`repo.config_home`); class `setUp` becomes a per-file fixture on `repo`; `GuideWorkflowTestCase` becomes a fixture in `tests/test_guide_workflow.py`. Branched from `task-10187` (stacked chain, decided with the human). Baseline: 1500 tests collected.

## Notes

### 2026-12-02T22:36:36Z zesty-jade-newt

Baseline 1500 tests collected; after 1500. Criterion 1 `rg` finds no matches. `make check test`: 1500 passed, 837 subtests passed. Decided: direct `os.environ[...] =` and `os.chdir` in converted tests -> `monkeypatch`, because `RepoTestCase` restored the environment after each test and the `repo` fixture does not. Decided: tests that never touched the repository or environment (pure functions) no longer take `repo`. Decided: the second `test_loads` in `tests/test_config.py` -> `test_user_contexts_loads`, because flattening made the names clash. The `os.chdir` calls left in `tests/test_init_workflow.py` are inside `TestFirstTimeWorktreeInit(CliTestCase)`, which a later ticket converts.

### 2026-12-02T22:59:30Z lively-white-falcon

Reviewed: Converted tests retain their coverage and pass.
1: pass - the specified rg command found no matching classes; GuideWorkflowTestCase is removed.
2: pass - make check passed; uv run pytest --collect-only -q tests | tail -1 reported 1500 tests, matching the recorded baseline. make test passed: 1500 tests and 837 subtests.

## Summary

Converted every class built on `RepoTestCase` or `GuideWorkflowTestCase` in `tests/test_[a-m]*.py` (18 files) to pytest functions on the `repo` fixture, in four commits; `GuideWorkflowTestCase` is gone (now `workflow_repo`/`tickets_repo` fixtures in `tests/test_guide_workflow.py`). Class `setUp` methods became per-file fixtures returning small dataclasses; environment and cwd changes use `monkeypatch` so nothing leaks. `tests/conftest.py` and `tests/support.py` unchanged. Branch is stacked on `task-10187`, which is stacked on `task-10195`.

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
- 2026-12-02T22:28:20Z zesty-jade-newt: wrote the plan
- 2026-12-02T22:28:20Z zesty-jade-newt todo → doing
- 2026-12-02T22:36:36Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T22:36:36Z zesty-jade-newt doing → review
- 2026-12-02T22:59:30Z lively-white-falcon: changed notes
- 2026-12-02T22:59:30Z lively-white-falcon review → done
