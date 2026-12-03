---
title: Start the agent on a `todo` ticket whose failing check may be its uncommitted work
status: done
labels:
  - epic:TASK-10149
created: 2026-11-27
---

## Description

When `chitty run` picks up a work ticket it runs the check first (`_run_check` in `src/chitty/run.py`). If the check fails on a `todo` ticket, `_handle_check_failure` decides what happens:

- The branch has committed work outside `chitty/` (`_branch_has_work`): add a `Check failed before this session` note and start the agent, because the failure may be the ticket's own unfinished work.
- No committed work and a clean worktree: `main` fails the check, so restore `todo` and stop the run.
- No committed work but **uncommitted** changes in the worktree: move the ticket to `error`. No agent starts, and every retry does the same.

The third case strands tickets. TASK-651 (2026-11-26) was moved from `error` to `todo` with a note asking the worker to revert an uncommitted edit to `tests/test_next.py`; that edit failed the check, so the runner sent it straight back to `error` without starting a worker.

Change: in `_handle_check_failure`, treat a `todo` ticket as having work when its worktree has uncommitted changes outside `chitty/`, judged with the existing `_has_work` on the paths `_run_check` already collects from `git.uncommitted_paths` before running the check; pass that list into `_handle_check_failure`, which today receives only the `detail` string. That case then follows the committed-work path: note and start the agent. The note already names the uncommitted files, so the worker can see them.

Decided: fix the runner rather than add guide text asking planners to commit or discard work-in-progress first. The runner already starts the agent for committed work-in-progress; uncommitted work deserves the same, and code cannot be skipped the way guide text can.

No property test: the rule reuses `_has_work`, already property-tested in `tests/test_property_branch_work.py`; the change only gives it one more set of paths, covered by the example test in criterion 1.

Out of scope: uncommitted changes only under `chitty/` (still `error`, as now); `doing` and `error` tickets (already start the agent); review mode; work-in-progress the rebase step could not restore and left only in `refs/chitty/stash/<ID>` (the worktree is clean, so the run reports that `main` fails); the dirty-worktree message in TASK-10025.

## Acceptance Criteria

- [x] In `tests/test_next.py`, replace `test_run_check_failure_names_uncommitted_worktree_changes` with `test_run_check_failure_on_todo_ticket_with_uncommitted_work_starts_agent`: a `todo` ticket, a worktree holding uncommitted `left.py`, and a failing check start the agent, whose fake moves the ticket to `review` as in `test_run_check_failure_on_todo_ticket_with_work_starts_agent`; the ticket the agent sees has a `Check failed before this session` note naming `left.py`, and the ticket ends in `review`, not `error`. It fails on `main` today.
- [x] In `docs/plan/next-action-and-runner.md`, the work-mode sentence "A `todo` ticket whose branch changes files outside `chitty/` is treated the same way." becomes "A `todo` ticket whose branch, or whose uncommitted changes, touch files outside `chitty/` is treated the same way."
- [x] Regression tests: `tests/test_next.py::test_run_check_failure_on_todo_ticket_with_work_starts_agent`, `tests/test_next.py::test_run_check_failure_on_todo_ticket_with_only_ticket_commits_stops_run`, `tests/test_next.py::test_run_check_failure_on_todo_ticket_stops_run`, `tests/test_property_branch_work.py::test_has_work`.

## Plan

Replace the existing dirty-worktree test and confirm it fails; pass the pre-check uncommitted paths into failure handling and reuse the existing work classifier, then update the runner plan and run checks and regression tests.

## Notes

### 2026-12-03T13:42:15Z calm-ebony-zander

The new uncommitted-work test fails before the fix: the runner reports todo to error instead of starting the agent.

### 2026-12-03T13:48:57Z lively-yellow-wren

Reviewed: Implementation and complete diff inspected; make check passes.
1: pass - New pytest test passes; applying its test diff to the merge base and running it fails with todo → error instead of doing → review.
2: pass - docs/plan/next-action-and-runner.md contains the requested sentence.
3: pass - All four named regression tests pass with pytest (five tests passed including criterion 1).

## Summary

A failing pre-agent check now starts the work agent for a todo ticket with uncommitted non-ticket work, preserving the existing note naming the files. The new test failed before the fix and passes alongside the four requested regressions; make check passes.

## History

- 2026-11-27T08:49:15Z mellow-amber-wren → backlog
- 2026-11-27T08:49:16Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:27Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:04Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:25Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:48:09Z plan-loop: changed owner
- 2026-12-03T10:48:09Z plan-loop to-plan → planning
- 2026-12-03T10:49:36Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T10:49:36Z plan-loop planning → cold-read
- 2026-12-03T10:50:33Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:50:33Z plan-loop cold-read → planning
- 2026-12-03T10:50:35Z plan-loop planning → todo
- 2026-12-03T10:50:40Z plan-loop todo → to-approve
- 2026-12-03T11:39:02Z human: changed owner
- 2026-12-03T11:39:02Z human to-approve → todo
- 2026-12-03T13:39:36Z calm-ebony-zander todo → doing
- 2026-12-03T13:41:50Z calm-ebony-zander: wrote the plan
- 2026-12-03T13:42:15Z calm-ebony-zander: changed notes
- 2026-12-03T13:43:20Z calm-ebony-zander: changed summary
- 2026-12-03T13:45:14Z calm-ebony-zander doing → review
- 2026-12-03T13:48:57Z lively-yellow-wren: changed notes; ticked acceptance criteria
- 2026-12-03T13:48:57Z lively-yellow-wren review → done
