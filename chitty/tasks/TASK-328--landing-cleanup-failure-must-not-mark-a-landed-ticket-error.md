---
title: Landing cleanup failure must not mark a landed ticket error
status: done
labels:
  - epic:TASK-10154
difficulty: low
created: 2026-11-13
---

## Description

Once `_land_locked` in `src/chitty/run.py` has fast-forwarded `main`, the work has landed. The only steps left are `git.remove_worktree` and `git.delete_branch`. Today a failure in either one is raised like any other landing failure, and that misstates what happened:

- Under `chitty run` (review passes, then `_run_ticket_with_log` lands), the `ChittyError` reaches `_record_ticket_error`. That commits `status: error` on the ticket branch, with a note telling the person to start a repair agent. `main` already holds the ticket as `done`, so a repair agent would work on a ticket that has already landed.
- If `delete_branch` fails after the worktree is gone, `_record_ticket_error` raises "worktree ... is gone", which hides the real error.

A real failure: `git worktree remove` refuses a worktree that has an untracked file that is not ignored (ignored files do not). A landing check that writes a stray file is enough.

Change: once `main` has been fast-forwarded, a cleanup failure must not raise. `_land_locked` prints one line to stderr, `kept worktree <path> and branch <branch> after landing <ID>: <git error>` (name only the branch if the worktree was already removed), then returns `True` as a successful landing. It does not edit the ticket. This line is the only sign that cleanup was left; `_land_pending` still prints `landed <ID>`. The next `chitty run` already calls `_remove_merged_branches`, which removes the merged branch once its worktree is clean, or prints `kept merged branch <branch>: worktree has uncommitted changes`. No new command is needed.

Scope: the two cleanup calls at the end of `_land_locked`, and the existing test that expects removal failure to raise.

Out of scope: failures before `main` moves (these already leave `main` unchanged and record an error); `chitty land` in `src/chitty/land.py`, which does not remove worktrees; interruption with Ctrl-C during cleanup.

No property test: each case is a single Git subprocess failing at a fixed point, with no pure core to vary.

## Acceptance Criteria

- [x] New test `tests/test_landing.py::TestLanding::test_cleanup_failure_after_main_advances_still_lands` (fails today with `ChittyError`): use a real repository, with no mocks. The landing check writes an untracked file `stray.txt` at the worktree root (not under `.chitty/`, which is excluded). `_land` returns `True`. `main` equals the ticket branch tip, and the worktree and branch still exist. Stderr contains `kept worktree` and `after landing TASK-1:`.
- [x] New test `tests/test_review_merge.py::TestReviewMerge::test_cleanup_failure_after_landing_keeps_ticket_done` (fails today because the ticket goes to `error`), in the style of `test_landing_failure_records_error_on_branch_without_advancing_main`. The reviewer sets the ticket to `done`, and the landing check writes `stray.txt` at the worktree root. `chitty run --mode review` exits 0 and its last stdout line is `TASK-1: review → done`. The ticket file on both `main` and `task-1` says `status: done` and has no `Runner error` note.
- [x] Rewrite `tests/test_landing.py::TestLanding::test_failed_worktree_removal_is_retried_after_removal_cause_is_fixed`: drop the `remove_worktree` patch and use a real `stray.txt` written by the landing check. The first `_land` call returns `True`. After `stray.txt` is deleted, `chitty run` removes the worktree and branch and prints `removed merged branch task-1` to stderr. Regression tests: `tests/test_run_removes_merged_branches.py::TestRunRemovesMergedBranches`, `tests/test_landing.py::TestLanding::test_failed_landing_check_keeps_main_unchanged`.

## Plan

Add real-repository regression tests for cleanup failures and retry, verify they fail before the fix, then catch post-landing Git cleanup errors and report the remaining resources without changing ticket status. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-02T12:57:51Z lively-teal-heron

Before the fix, all three cleanup regression tests failed: both direct landing tests raised ChittyError and the review run reported done → error.

### 2026-12-02T13:08:33Z witty-navy-heron

Reviewed: cleanup failures leave landed tickets done and retry on a later run.
1: pass - make check passed; the new landing test failed on the merge base with ChittyError from git worktree remove.
2: pass - make check passed; the new review test failed on the merge base with TASK-1: done → error instead of review → done.
3: pass - make check passed, including both specified regression tests; the rewritten retry test failed on the merge base with ChittyError from git worktree remove.

## Summary

Post-landing cleanup errors now report the retained resources without changing the landed ticket; subsequent runs retry cleanup. Real Git tests cover landing, review, and retry. All three regression tests failed before the fix; make check passed.

## History

- 2026-11-13T23:28:01Z mellow-umber-lapwing → backlog
- 2026-11-13T23:28:34Z mellow-umber-lapwing: changed description
- 2026-11-30T20:31:20Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:14Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:58Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:13:53Z plan-loop: changed owner
- 2026-12-01T23:13:53Z plan-loop to-plan → planning
- 2026-12-01T23:15:22Z plan-loop: changed title, difficulty, description, acceptance criteria
- 2026-12-01T23:15:22Z plan-loop planning → cold-read
- 2026-12-01T23:16:21Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:16:21Z plan-loop cold-read → planning
- 2026-12-01T23:16:23Z plan-loop planning → to-approve
- 2026-12-01T23:16:30Z plan-loop: changed description
- 2026-12-02T11:09:17Z human: changed owner
- 2026-12-02T11:09:17Z human to-approve → todo
- 2026-12-02T12:54:40Z lively-teal-heron todo → doing
- 2026-12-02T12:57:03Z lively-teal-heron: wrote the plan
- 2026-12-02T12:57:51Z lively-teal-heron: changed notes
- 2026-12-02T13:00:40Z lively-teal-heron: changed summary
- 2026-12-02T13:02:46Z lively-teal-heron doing → review
- 2026-12-02T13:08:33Z witty-navy-heron: changed notes; ticked acceptance criteria
- 2026-12-02T13:08:33Z witty-navy-heron review → done
