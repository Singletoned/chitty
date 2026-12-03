---
title: Runner worktree writes use `main`'s ticket copy instead of the branch's
status: done
labels:
  - epic:TASK-376
  - bug
created: 2026-11-19
---

## Description

Rule (the person, 2026-11-26, `docs/plan/principles.md`): off `main`, Chitty reads and writes the current branch's copy of a ticket and warns about changes elsewhere. The runner breaks this rule in ticket worktrees. On 2026-11-19 this (or a stale copy) set TASK-388 to `error` after it had landed and dropped its passing review note.

Every runner write in a ticket worktree goes through `Repo.edit` in `src/chitty/store.py` (for example `_record_ticket_error`, `_fail_review` and `_block_dirty_review` in `src/chitty/run.py`). `Repo.edit` reads the ticket with `self.find`, which picks a copy from `main`, `task-<n>` or its remote-tracking refs (`_choose_source`). If `main` changed the ticket after the branch split, it picks `main`'s copy. The runner passes `skip_current_version=True`, so `main`'s copy is written into the worktree and committed on `task-<n>`, dropping the branch's own changes.

Change, in `src/chitty/store.py`: when `self.own_ticket_branch(task_id)` returns a branch, `Repo.edit` returns `self.edit_planning(task_id, edit, branch)[0]`, as `edit_current` already does. It edits the working-tree copy and adds `_planning_conflict_warnings` to the `Change`. If the worktree has no copy of the ticket, `edit_planning` refuses with `no local draft for <ID>`; that loud error is intended. `chitty edit --human` in a ticket worktree also uses `Repo.edit`, and gets the same behaviour, which matches the rule. `Repo.find`, `_choose_source` and `run.py` do not change.

Test: add `test_repo_edit_keeps_branch_copy_after_main_change` to `TestOwnWorktreeWrites` in `tests/test_own_worktree_writes.py`. After `self.change_main()`, call `Repo.open(self.worktree).edit(TaskId("TASK", 6), Edit(status="error", note="Runner error", skip_verdicts=True, skip_current_version=True))`. On `task-6`, `git show HEAD:<ticket path>` has `status: error`, `Description.` and no `Main change.`. Then the returned `Change.warnings` contain `branch_change_warning(TaskId("TASK", 6), "refs/heads/main", "todo")`. No property test: one fixed Git state, which reproduces the bug.

Out of scope: removing `Edit.skip_current_version` (`main_repo.edit` in `_run_ticket` still uses it on `main`), changing which copy `Repo.find` reads (`tests/test_ticket_placement_reads.py` specifies that), and the runner starting a review of a ticket that `main` showed as `done` (`_run_ticket` now checks the status before it starts an agent).

## Acceptance Criteria

- [x] `tests/test_own_worktree_writes.py::TestOwnWorktreeWrites::test_repo_edit_keeps_branch_copy_after_main_change` passes, and fails before the change because `task-6` gets `Main change.` (record it in a note)
- [x] Regression tests: `tests/test_own_worktree_writes.py`, `tests/test_edit_human.py`, `tests/test_run_errors_on_branch.py` and `tests/test_ticket_placement_reads.py` pass; `make check` passes

## Plan

Add the specified regression test using the existing worktree fixture, confirm it fails before the fix, then route own-ticket Repo.edit calls through edit_planning. Run the specified regression tests and checks.

## Notes

### 2026-12-03T23:01:58Z intrepid-white-falcon

Decided: the named test class no longer exists -> add the requested class with the new test, using the existing function-based fixture, because this preserves the exact acceptance-test path without restructuring other tests.

### 2026-12-03T23:02:30Z intrepid-white-falcon

Before the fix, the new regression test failed: task-6 contained Main change. instead of Description. after Repo.edit.

### 2026-12-03T23:18:37Z honest-umber-stoat

Reviewed: implementation and complete diff checked.
1: pass - The named test passes on the branch; with its test diff applied to the merge-base, `PYTHONPATH=src pytest -q tests/test_own_worktree_writes.py::TestOwnWorktreeWrites::test_repo_edit_keeps_branch_copy_after_main_change` failed because the committed description contained `Main change.` instead of `Description.`. The worker recorded the failure in a note.
2: pass - `.venv/bin/pytest -q` on the four specified files: 27 passed, 91 subtests passed; `make check` passed.

## Summary

Repo.edit now edits the local ticket copy on its own branch and returns conflict warnings. The regression reproduced the overwritten description before the fix; all four requested regression files and make check pass.

## History

- 2026-11-19T20:55:07Z sunny-white-dormouse → backlog
- 2026-11-19T20:55:08Z sunny-white-dormouse: changed notes
- 2026-11-30T20:30:39Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:10:51Z sunny-bronze-yellowhammer: changed notes
- 2026-12-01T16:41:02Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:18:11Z plan-loop: changed owner
- 2026-12-01T23:18:11Z plan-loop to-plan → planning
- 2026-12-01T23:34:40Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-01T23:34:40Z plan-loop planning → cold-read
- 2026-12-01T23:36:17Z plan-loop cold-read → planning
- 2026-12-01T23:36:20Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:36:20Z plan-loop planning → to-approve
- 2026-12-03T22:51:14Z human: changed owner
- 2026-12-03T22:51:14Z human to-approve → todo
- 2026-12-03T22:57:38Z intrepid-white-falcon todo → doing
- 2026-12-03T23:01:58Z intrepid-white-falcon: changed notes; wrote the plan
- 2026-12-03T23:02:30Z intrepid-white-falcon: changed notes
- 2026-12-03T23:08:20Z intrepid-white-falcon: changed summary; ticked acceptance criteria
- 2026-12-03T23:12:08Z intrepid-white-falcon doing → review
- 2026-12-03T23:18:37Z honest-umber-stoat: changed notes
- 2026-12-03T23:18:37Z honest-umber-stoat review → done
