---
title: Pytest functions for tests on shared `CliTestCase` bases
status: todo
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

- [ ] `! rg -n '\b(ReviewMergeTestCase|LandingTestCase|RunLockTestCase|SharedIdFixture|SourceCopyErrorChecks|WorkflowCase)\b' tests` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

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
