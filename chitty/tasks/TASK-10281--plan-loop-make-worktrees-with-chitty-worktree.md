---
title: 'Plan loop: make worktrees with `chitty worktree`'
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10282
  - TASK-10284
created: 2026-12-03
moved_from: TASK-M2RBN5
---

## Description

`run` in `scripts/plan_loop.py` makes each planning worktree with `git worktree add` and no setup, so `.venv/bin/chitty` is missing there and cold readers fail (exit 127).

Replace that call with `chitty worktree plan loop-<lower-case ID>` (using the script's `chitty` variable) and use the path, the only thing it prints on stdout. Strip the newline. Let its stderr through: `command(..., capture=True)` hides it, so make the helper capture only stdout. Branch and directory keep today's names: `plan/loop-task-1` and `.worktrees/plan-loop-task-1`. If the command fails, the script raises as it does today when `git worktree add` fails, leaving the ticket claimed.

Today, when a session fails, `run` removes the worktree only if `git status --porcelain --ignored` is empty (and there is no record or commit). Setup leaves ignored files (such as `.venv/` and `.chitty/`), so instead compare that output with what it printed just after the worktree was made, before the session starts. Add two pure functions and use them in `run`:

- `worktree_arguments(task_id)`: the list of arguments after `chitty`.
- `session_left_nothing(record_exists, status_before, status_after, commits)`: the `clean` value `TASK-10284` passes to `failure_message`. True when there is no record, the two status outputs are equal and `commits` (the `git rev-list` output, a string) is `""`.

`git worktree remove` already removes ignored files.

As the person decided for this file (`TASK-10284`), tests start no process and use no Git. So no test runs the real command from `run`.

Out of scope: the cold-reader agent file (`TASK-10267`); resuming sessions; what happens to a claimed ticket when setup fails.

## Acceptance Criteria

- [x] In `tests/test_plan_loop.py`: property tests `test_worktree_arguments` (vary the ticket ID: the result is `worktree`, `plan` and `loop-` plus the lower-case ID) and `test_session_left_nothing` (vary all four inputs: true exactly when there is no record, the statuses match and there are no commits). Each fails when the function it tests returns `None`.
- [x] `git grep -nE '"worktree", "add"' scripts/plan_loop.py` prints nothing, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

## Plan

Add pure property tests for worktree arguments and unchanged failed sessions, verify they fail before implementation, then create worktrees through Chitty, capture the initial status and compare it on failure. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-03T20:38:37Z vivid-zinc-badger

Both new property tests failed against temporary functions returning None before implementation; both pass with the implementation.

### 2026-12-03T21:00:19Z kind-navy-toad

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10281`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10281-20261203204146486018Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-03T23:08:55Z upbeat-hazel-quail

Runner error cleared. Cause: `tests/test_run_timeout.py::test_run_timeout_records_usage_and_exits_one` was flaky under load (Python startup could exceed its 2-second timeout). Fixed on `main` ("Make timeout test independent of Python startup time"), with a slow-start run that fails before and passes after. Rebased onto `main`; the only conflict was the import list in `tests/test_plan_loop.py`. `make check` and `make test` pass on the rebased branch (1526 passed).

### 2026-12-03T23:30:13Z calm-amber-marten

Reviewed: implementation and complete diff checked.
1: pass - Both property tests fail with None-returning stubs in a temporary merge-base worktree: pytest -q tests/test_plan_loop.py -k 'test_worktree_arguments or test_session_left_nothing' reports 2 failed; both pass with the implementation.
2: pass - git grep -nE '"worktree", "add"' scripts/plan_loop.py prints nothing; .venv/bin/pytest -q tests/test_plan_loop.py reports 20 passed.

### 2026-12-04T23:13:25Z witty-hazel-quail

Sump occurrence `a4f687001e764bb7ba7ebfcd83560583` is the pre-fix timeout-test failure described above, not a plan-loop regression. The slow-start fix is `0c09d2e5d` on `main`.

## Summary

Planning worktrees now use Chitty setup and failed sessions are cleaned up only when their status matches the post-setup baseline. Added property tests; make check and the plan-loop tests pass.

## History

- 2026-12-03T13:06:30Z plan-loop → planning
- 2026-12-03T13:07:01Z plan-loop: changed dependencies
- 2026-12-03T13:07:11Z plan-loop planning → cold-read
- 2026-12-03T13:08:29Z plan-loop: changed description, acceptance criteria
- 2026-12-03T13:08:29Z plan-loop cold-read → planning
- 2026-12-03T13:08:41Z plan-loop: changed owner
- 2026-12-03T13:08:41Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-M2RBN5
- 2026-12-03T15:37:33Z plan-loop: changed owner, dependencies, description, acceptance criteria
- 2026-12-03T15:37:33Z plan-loop to-approve → planning
- 2026-12-03T15:37:36Z plan-loop planning → cold-read
- 2026-12-03T15:39:07Z plan-loop: changed description
- 2026-12-03T15:39:07Z plan-loop cold-read → planning
- 2026-12-03T15:39:11Z plan-loop: changed owner
- 2026-12-03T15:39:11Z plan-loop planning → to-approve
- 2026-12-03T19:30:41Z human: changed owner
- 2026-12-03T19:30:41Z human to-approve → todo
- 2026-12-03T20:35:50Z vivid-zinc-badger todo → doing
- 2026-12-03T20:37:38Z vivid-zinc-badger: wrote the plan
- 2026-12-03T20:38:37Z vivid-zinc-badger: changed notes
- 2026-12-03T20:39:03Z vivid-zinc-badger: changed summary
- 2026-12-03T20:40:38Z vivid-zinc-badger doing → review
- 2026-12-03T21:00:19Z kind-navy-toad: changed notes
- 2026-12-03T21:00:19Z kind-navy-toad review → error
- 2026-12-03T23:08:55Z upbeat-hazel-quail: changed notes
- 2026-12-03T23:08:55Z upbeat-hazel-quail error → review
- 2026-12-03T23:30:13Z calm-amber-marten: changed notes; ticked acceptance criteria
- 2026-12-03T23:30:13Z calm-amber-marten review → done
- 2026-12-04T23:13:25Z witty-hazel-quail: changed notes
