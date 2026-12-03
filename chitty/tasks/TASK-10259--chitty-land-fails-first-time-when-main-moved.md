---
title: "`chitty land` fails first time when `main` moved"
status: done
labels:
  - bug
  - epic:TASK-10154
depends_on:
  - TASK-10237
created: 2026-12-02
---

## Description

`chitty land` (`land()` in `src/chitty/land.py`) reads the `main` tip as `base`, rebases the branch onto it, squashes, commits, and only then takes `locks.main_checkout_lock` to fast-forward `main` (`git.fast_forward`, which runs `git merge --ff-only`). If `main` moves in between (a runner landing or a Chitty write in the main checkout, which both take that lock), the fast-forward fails with git's "Not possible to fast-forward, aborting" hint. A second `land` then succeeds because it reads the new tip. Seen planning TASK-73 on `plan/loop-task-73` on 2026-12-02.

Fix: in `land()`, find the main checkout (`git.main_checkout(root)`) before reading `base` and hold `locks.main_checkout_lock(main_root)` from reading `base` until `git.fast_forward` returns. The lock is re-entrant only within one thread; renumbering runs in the linked worktree and takes no lock, so nothing deadlocks. Keep the existing checks inside the lock (main checkout on `main`, `git.require_clean`). `land` runs no tests, so the lock is held only briefly.

Out of scope: commits made to `main` without Chitty (for example a plain `git commit` in the main checkout), which do not take the lock; rolling back a refused `land` (TASK-10237); `chitty run` landing in `src/chitty/run.py`, which already retries.

No property test: the bug is a race with another writer, an external process with no pure core.

## Acceptance Criteria

- [x] New test `tests/test_land.py::TestPlanLand::test_land_waits_for_main_checkout_lock`: patch `chitty.git.rebase_onto` with a wrapper (`unittest.mock.patch.object(..., wraps=...)`) that starts a thread making a Chitty write in the main checkout (through `Repo`, which takes `locks.main_checkout_lock` itself), waits for it with a bounded `join(timeout=...)` (timeout a module constant; never an unbounded join, which would hang once the fix holds the lock), then calls the real `rebase_onto`. `land` succeeds; after it returns, join the thread and assert `main` holds both the landed plan commit and the other write. It fails without the fix. Regression tests: `tests/test_land.py::TestPlanLand::test_land_tickets`, `tests/test_land.py::TestTaskLand::test_task_land_guards`.

## Plan

Add a bounded concurrent main-checkout write regression test and confirm it fails; hold the main checkout lock from reading the base through fast-forward, then run formatting and checks.

## Notes

### 2026-12-03T09:52:13Z mellow-amber-marten

Decided: regression test locations -> use the existing module-level tests in tests/test_land.py, because the named test classes do not exist.

### 2026-12-03T09:52:46Z mellow-amber-marten

Regression test fails before the fix: the concurrent write advances main and renumbering raises ProvisionalOffMain.

### 2026-12-03T10:01:39Z mellow-umber-marten

Reviewed: Lock scope and concurrent write verified.
1: pass - `.venv/bin/pytest -q tests/test_land.py::test_land_waits_for_main_checkout_lock tests/test_land.py::test_land_tickets tests/test_land.py::test_task_land_guards` passed (3 tests, 5 subtests). Applied the test diff to a merge-base worktree and ran the new test with `PYTHONPATH` pointing at its `src`; it failed with `ProvisionalOffMain: rebase onto main first` without the fix.

## Summary

Held the main checkout lock from base lookup through fast-forward; added a concurrent write regression test. The test fails before the fix and passes afterwards. make check and make test pass.

## History

- 2026-12-02T15:48:38Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:39Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:15Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:54Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:45Z kind-ebony-gannet: changed labels
- 2026-12-02T22:47:01Z plan-loop: changed owner
- 2026-12-02T22:47:01Z plan-loop to-plan → planning
- 2026-12-02T22:48:08Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-02T22:48:08Z plan-loop planning → cold-read
- 2026-12-02T22:49:31Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-02T22:49:31Z plan-loop cold-read → to-approve
- 2026-12-03T09:49:22Z human: changed owner
- 2026-12-03T09:49:22Z human to-approve → todo
- 2026-12-03T09:49:50Z mellow-amber-marten todo → doing
- 2026-12-03T09:52:13Z mellow-amber-marten: changed notes; wrote the plan
- 2026-12-03T09:52:46Z mellow-amber-marten: changed notes
- 2026-12-03T09:55:39Z mellow-amber-marten: changed summary; ticked acceptance criteria
- 2026-12-03T09:57:35Z mellow-amber-marten doing → review
- 2026-12-03T10:01:39Z mellow-umber-marten: changed notes
- 2026-12-03T10:01:39Z mellow-umber-marten review → done
