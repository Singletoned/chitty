---
title: Pytest functions for `RepoTestCase` tests, files `n`–`z`
status: done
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

- [x] `rg -n '^class \w+\((RepoTestCase|StoreTestCase|PlanLoopCase|GuideWorkflowTestCase)\)' tests` prints only `CliTestCase` in `tests/test_cli.py`.
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Same approach as TASK-10189 (shared brief, parallel sub-agents over disjoint files, one commit per batch). `StoreTestCase` (`tests/test_store.py`) and `PlanLoopCase` (`tests/test_plan_loop.py`) become fixtures; `tests/test_check.py`, which inherits `StoreTestCase`, is converted in the same batch as `tests/test_store.py`. Branched from `task-10189` (stacked chain, decided with the human). Baseline: 1500 tests collected.

## Notes

### 2026-12-02T22:47:13Z zesty-jade-newt

Baseline 1500 tests collected; after 1500. Criterion 1 `rg` prints only `tests/test_cli.py:81:class CliTestCase(RepoTestCase):`. `make check test`: 1500 passed, 837 subtests passed. Every multi-line string literal in changed test files matches `main` (checked with `ast`), except the new `ticket` helper in `tests/test_ref_snapshot.py`. Decided: `os.chdir` inside a per-example or per-subtest `try`/`finally` stays, because it restores the directory each time, which `monkeypatch.chdir` would not. Decided: `tests/test_check.py` imports `Store`/`open_store` from `tests/test_store.py` and defines its own `store` fixture, because importing a fixture trips ruff.

### 2026-12-02T23:13:09Z eager-coral-puffin

Reviewed: Conversion preserves the collected tests and their assertions; existing fault-injection checks still detect their mutants.
1: pass - the specified rg command prints only tests/test_cli.py:81:class CliTestCase(RepoTestCase):.
2: pass - make check passed; uv run pytest --collect-only -q tests | tail -1 reported 1500 tests, matching the recorded baseline. make test passed (1500 tests, 837 subtests); uv run pytest -q tests/test_run_agent_output.py tests/test_ticket_placement_reads.py -k 'output_is_appended or mutant' passed the existing injected-mutant checks (5 tests, 2 subtests).

## Summary

Converted every class built on `RepoTestCase`, `StoreTestCase` or `PlanLoopCase` in `tests/test_[n-z]*.py` and `tests/test_check.py` (20 files) to pytest functions on the `repo` fixture, in five commits. `StoreTestCase` became a `Store` dataclass and `store` fixture in `tests/test_store.py`; `PlanLoopCase` became a `PlanLoop` dataclass and `loop` yield fixture in `tests/test_plan_loop.py`. Environment and cwd changes use `monkeypatch`; borrowed `SourceCopyErrorChecks`/`TestTicketIds` Git helpers in two files now use `tests/support.py`. Branch is stacked on `task-10189`.

## History

- 2026-12-02T11:55:40Z plan-loop → planning
- 2026-12-02T11:56:09Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:56:54Z plan-loop planning → cold-read
- 2026-12-02T12:02:13Z plan-loop cold-read → planning
- 2026-12-02T12:02:17Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-RDTCGA
- 2026-12-02T13:53:34Z human: changed owner
- 2026-12-02T13:53:34Z human to-approve → todo
- 2026-12-02T22:36:49Z zesty-jade-newt: wrote the plan
- 2026-12-02T22:36:49Z zesty-jade-newt todo → doing
- 2026-12-02T22:47:13Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T22:47:13Z zesty-jade-newt doing → review
- 2026-12-02T23:13:09Z eager-coral-puffin: changed notes
- 2026-12-02T23:13:09Z eager-coral-puffin review → done
