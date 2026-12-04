---
title: Keep a passed ticket `done` when a dirty main checkout stops landing
status: done
labels:
  - epic:TASK-10154
created: 2026-11-24
---

## Description

When the main checkout is dirty at landing, `chitty run` moves a ticket whose review passed to `error`. A dirty main checkout is usually a stray file from another session and clears on its own, so the ticket should stay `done` and land on a later run.

Seen in echonomicon on 2026-11-24: echonomicon TASK-199 passed review, then went `done` → `error` 7 seconds later because a planning session had left an untracked log file in the main checkout. Getting it back needed a new review or a repair agent.

How it works now (`src/chitty/run.py`):

- `_land_locked` calls `git.require_clean(main_root)` before rebasing and again just before the fast-forward. `git.require_clean` (`src/chitty/git.py`) raises a plain `ChittyError` starting `working tree is dirty`.
- After a review, `_run_ticket` calls `_land`; its `except ChittyError` calls `_record_ticket_error`, which moves the ticket to `error`.
- At the start of each run, `_land_pending` retries every local ticket branch whose ticket is `done`. If `_land` raises there, the whole run exits non-zero, which stops `chitty run --loop`.

Change:

- `git.require_clean` raises a new `DirtyWorkingTree` (a `ChittyError` subclass in `git.py`) when the tree is dirty, with the same message. Other failures keep raising plain `ChittyError`.
- After a review, if `_land` raises `DirtyWorkingTree`, the ticket stays `done` on its branch, the worktree and branch stay, and the runner prints to stderr `not landed TASK-<n> yet: the main checkout is dirty; a later run retries it` followed by the error message. The run exits 0. Stdout still shows `TASK-<n>: review → done`, which is true; the stderr line is the sign that landing waits. The retry loop in `_land_locked` already re-raises the original error when `main` has not moved, so `DirtyWorkingTree` reaches the caller from either clean check.
- In `_land_pending`, if `_land` raises `DirtyWorkingTree`, print the same message, stop trying further pending tickets (they would hit the same dirty checkout) and return `None`, so the run goes on to choose new work. The run does not exit non-zero for this.

Tests use the `review_repo` fixture (`tests/test_review_merge.py`) and the `landing` fixture (`tests/test_landing.py`); a test can dirty the main checkout from a fake review agent or by writing an untracked file in `review_repo.root` / `landing.root` before calling the runner.

Out of scope:

- Landing despite untracked files that the fast-forward would not overwrite.
- Recovering tickets already in `error` from this cause: TASK-10265.
- Other landing failures (conflicts, protected files, dirty ticket worktree, failing check) keep their current handling.

## Acceptance Criteria

- [x] New test `tests/test_review_merge.py::test_dirty_main_at_landing_keeps_ticket_done`: a review agent passes the ticket and writes an untracked file in the main checkout; `chitty run --mode review` exits 0, stderr says `not landed TASK-1 yet`, `main` does not move, the ticket on branch `task-1` is `done` with no `Runner error` note, and the worktree still exists. Fails today because the ticket goes to `error`. No property test: one fixed runner path with no varying input.
- [x] New test `tests/test_landing.py::test_pending_landing_skips_dirty_main_then_lands`: with a finished `TASK-1` branch and an untracked file in the main checkout, `_land_pending(landing.main_repo)` returns `None` without raising and leaves `main` and the worktree unchanged; after the file is removed, a second `_land_pending` lands `TASK-1`. Fails today because the first call raises. Also change `tests/test_landing_retry.py::test_fast_forward_failure_without_main_move_is_not_retried` (its landing check dirties the main checkout, so it reaches the second clean check) to use `pytest.raises(DirtyWorkingTree)`. Regression tests: `tests/test_landing.py::test_dirty_main_checkout_refuses_without_changing_history`, `tests/test_landing.py::test_pending_landing_failure_is_completed_by_a_later_run`, `tests/test_review_merge.py::test_landing_failure_records_error_on_branch_without_advancing_main`.

## Plan

Add failing runner and pending-landing tests, then distinguish dirty working trees with a typed error and defer landing at both runner entry points. Run regression tests and checks, format, and commit.

## Notes

### 2026-12-03T13:01:20Z youthful-bronze-crane

Before the fix both new tests failed: review changed done to error, and pending landing raised ChittyError for the dirty main checkout.

### 2026-12-03T13:10:31Z intrepid-amber-raven

Reviewed: dirty main checkout defers landing and retries safely; make check passes.
1: pass - test_dirty_main_at_landing_keeps_ticket_done passes; on merge-base with the new test it fails with stdout `TASK-1: done → error` instead of `review → done`.
2: pass - test_pending_landing_skips_dirty_main_then_lands passes; on merge-base with the new test it fails with `ChittyError: working tree is dirty`. The updated retry test and all three named regression tests pass. Ran the six named tests with `.venv/bin/pytest -q` (6 passed).

### 2026-12-04T23:13:17Z witty-hazel-quail

Sump triage: `TASK-10165` was a pre-fix instance. The review passed, but the untracked `tmp-10174-desc.md` in the main checkout made landing move the ticket to `error`. The checkout was cleaned and the ticket landed. `TASK-679` now defers landing without changing the ticket to `error`; recovery for older tickets still stuck there is covered by `TASK-10265`.

## Summary

Dirty main checkouts now defer landing without changing passed tickets from done; pending landings retry on later runs. Both new tests failed before the fix and pass afterward; make check and make test pass.

## History

- 2026-11-24T22:21:41Z zesty-coral-newt → backlog
- 2026-11-24T22:21:43Z zesty-coral-newt: changed notes
- 2026-11-24T22:39:27Z zesty-coral-newt: changed notes
- 2026-11-30T20:29:38Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:53Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:10Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T08:10:09Z plan-loop: changed owner
- 2026-12-03T08:10:09Z plan-loop to-plan → planning
- 2026-12-03T08:11:46Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T08:11:46Z plan-loop planning → cold-read
- 2026-12-03T08:12:57Z plan-loop: changed description, acceptance criteria
- 2026-12-03T08:12:57Z plan-loop cold-read → planning
- 2026-12-03T08:13:02Z plan-loop planning → to-approve
- 2026-12-03T11:41:14Z human: changed owner
- 2026-12-03T11:41:14Z human to-approve → todo
- 2026-12-03T12:58:22Z youthful-bronze-crane todo → doing
- 2026-12-03T13:00:36Z youthful-bronze-crane: wrote the plan
- 2026-12-03T13:01:20Z youthful-bronze-crane: changed notes
- 2026-12-03T13:04:25Z youthful-bronze-crane: changed summary
- 2026-12-03T13:06:22Z youthful-bronze-crane doing → review
- 2026-12-03T13:10:31Z intrepid-amber-raven: changed notes; ticked acceptance criteria
- 2026-12-03T13:10:31Z intrepid-amber-raven review → done
- 2026-12-04T23:13:17Z witty-hazel-quail: changed notes
