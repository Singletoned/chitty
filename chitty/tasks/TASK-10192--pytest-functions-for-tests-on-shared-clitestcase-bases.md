---
title: Pytest functions for tests on shared `CliTestCase` bases
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10194
created: 2026-12-02
moved_from: TASK-HCMMSF
---

## Description

Convert the test classes that inherit an intermediate base built on `CliTestCase` (about 30 classes in about 20 files), and remove those bases: `ReviewMergeTestCase` (`tests/test_review_merge.py`), `LandingTestCase` (`tests/test_landing.py`), `RunLockTestCase` (`tests/test_run_lock.py`), `SharedIdFixture` (`tests/test_renumber.py`), `SourceCopyErrorChecks` (`tests/test_source_copy_errors.py`) and `WorkflowCase` (`tests/test_guide_workflow_block.py`). `rg -l` on each name lists its users. `ReviewMergeTestCase` and `LandingTestCase` set up the slow runner tests, so make each a fixture shared through `tests/conftest.py`. Some files use a base without inheriting it: `tests/test_land.py` builds `LandingTestCase()` objects, and several files borrow `SourceCopyErrorChecks` methods as class attributes. Move what they use into fixtures or `tests/support.py` functions; a file that borrows only helpers keeps its own classes until its family ticket converts it.

Part of the move to pytest style (`epic:pytest-style`); follow the pattern that `TASK-498` set. Rewrite each test class as pytest test functions: `setUp` and shared helpers become fixtures or plain functions built on the `repo` or `cli` fixture in `tests/conftest.py` (put a fixture used by several files there; reuse the Git helpers in `tests/support.py`), `self.subTest` becomes the `subtests` fixture (built into pytest 9) and `self.addCleanup` becomes a `yield` fixture or `request.addfinalizer`. Before editing, record `uv run pytest --collect-only -q tests | tail -1`; keep every test, with the same meaning.

## Acceptance Criteria

- [x] `! rg -n '\b(ReviewMergeTestCase|LandingTestCase|RunLockTestCase|SharedIdFixture|SourceCopyErrorChecks|WorkflowCase)\b' tests` succeeds (no matches).
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Four parallel sub-agents by base family: `ReviewMergeTestCase` users; `LandingTestCase` users (including the `LandingTestCase()` objects in `tests/test_land.py`); `SourceCopyErrorChecks` users (borrowed helpers move to `tests/support.py`); `RunLockTestCase`, `SharedIdFixture` and `WorkflowCase`. The review-merge and landing setups become fixtures in `tests/conftest.py`. `tests/test_landing_check_setting.py`, which uses both, is converted after those two land in the branch. One commit per family. Branched from `task-10194` (stacked chain, decided with the human). Baseline: 1500 tests collected.

## Notes

### 2026-12-02T22:58:44Z zesty-jade-newt

Baseline 1500 tests collected; after 1500. Criterion 1 `rg` finds no matches. `make check test`: 1500 passed, 837 subtests passed. Every multi-line string literal in the changed files matches `task-10194` (checked with `ast`). Decided: the five pure `TestLandingCommand` tests and two `TestLandingCheckLoading` tests in `tests/test_landing_check_setting.py` (direct `CliTestCase` classes) were converted too, because that file had to be rewritten to drop both removed bases. Decided: `repo` and `cli` fixture bodies became `make_repo`/`make_cli` so `new_landing` can build fresh landing repositories for `tests/test_land.py` per subtest and per Hypothesis example through the same code as the `landing` fixture.

### 2026-12-02T23:24:08Z upbeat-bronze-raven

Reviewed: Converted shared-base tests and retained the recorded collection count; full suite passes.
1: pass - The specified rg command returned no matches.
2: pass - make check passed; uv run pytest --collect-only -q tests reported 1500 tests, matching the recorded baseline. make test passed: 1500 tests and 837 subtests.

## Summary

Removed the six shared `CliTestCase` bases. `ReviewMergeTestCase` and `LandingTestCase` became `ReviewMergeRepo`/`review_repo` and `LandingRepo`/`landing` (plus `make_landing`/`new_landing`) in `tests/conftest.py`; `SourceCopyErrorChecks` became `SourceCopy` in `tests/support.py` with a `source` fixture; `RunLockTestCase`, `SharedIdFixture` and `WorkflowCase` became per-file fixtures. Files that only borrowed `SourceCopyErrorChecks` helpers now call `tests/support.py` and keep their own `CliTestCase` classes for their family tickets. Branch is stacked on `task-10194`.

## History

- 2026-12-02T11:51:34Z plan-loop → planning
- 2026-12-02T11:52:20Z plan-loop planning → cold-read
- 2026-12-02T11:56:12Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-02T11:56:12Z plan-loop cold-read → planning
- 2026-12-02T11:56:47Z plan-loop planning → cold-read
- 2026-12-02T12:02:00Z plan-loop cold-read → planning
- 2026-12-02T12:02:03Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-HCMMSF
- 2026-12-02T13:53:16Z human: changed owner
- 2026-12-02T13:53:16Z human to-approve → todo
- 2026-12-02T22:47:48Z zesty-jade-newt: wrote the plan
- 2026-12-02T22:47:48Z zesty-jade-newt todo → doing
- 2026-12-02T22:58:44Z zesty-jade-newt: changed notes, summary; ticked acceptance criteria
- 2026-12-02T22:58:44Z zesty-jade-newt doing → review
- 2026-12-02T23:24:08Z upbeat-bronze-raven: changed notes
- 2026-12-02T23:24:08Z upbeat-bronze-raven review → done
