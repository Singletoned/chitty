---
title: 'Plan loop: block a ticket whose worktree cannot be prepared'
status: todo
labels:
  - epic:plan-loop
priority: high
difficulty: low
created: 2026-12-06
moved_from: TASK-XY3D22
---

## Description

In `run_plan` (`src/chitty/planning.py`), if the `chitty worktree task` or `chitty worktree plan` call that prepares the chosen ticket's worktree fails, the exception stops `chitty run --loop --mode plan`. The next pass picks the same ticket and fails again, so one ticket blocks all planning until a person fixes it. This happened with a rebase conflict on TASK-10185.

When that call fails, in this order:

1. Capture its stderr (today it is not captured).
2. Branch ticket only: find its worktree with `git.worktree_for_branch` for the ticket's branch (the lowercase ID, as `worktree_arguments` uses). If it exists and has a rebase in progress, run `git rebase --abort` there, before any edit. A non-branch ticket's `worktree plan` starts a new branch, so there is nothing to abort.
3. Set the ticket to `blocked`, owner cleared, with a note `Plan loop could not prepare the worktree:` followed by the stderr. A branch ticket has no claim yet: edit it from its worktree, so the edit commits to the branch copy, which `chitty show` and `chitty list` on `main` read (`ticket_source`). A non-branch ticket was already claimed as `planning` in the main checkout: edit it there.
4. End the pass with exit 0, so `--loop` continues; the blocked ticket is no longer `to-plan`, so it is not picked again.

`blocked` rather than `error`, because `error` tickets go to the work loop's repair agent, which works tickets rather than planning them. Other failures in the pass are unchanged.

## Acceptance Criteria

- [ ] A new test in `tests/test_planning.py`, `test_run_plan_blocks_unpreparable_ticket`, using the `runner` fixture and the agent-script setup of `test_run_plan_starts_and_resumes`, with the agent script writing a marker file when it runs. Setup: on branch `task-1`, commit a `to-plan` TASK-1 ticket file (so `chitty list --json` gives it a `branch`, as in the existing branch-ticket tests) and a change to `conflict.txt`; on `main`, commit a conflicting change to `conflict.txt`. Asserts: `chitty run --mode plan` exits 0; the marker file does not exist; `chitty show TASK-1` from the main checkout prints `status: blocked` and no `owner:` line, and its last note starts `Plan loop could not prepare the worktree:` and contains `rebase conflicts`; no rebase is in progress in `.worktrees/task-1`.

## History

- 2026-12-06T09:21:08Z witty-silver-jay → cold-read
- 2026-12-06T09:21:19Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T09:21:41Z witty-silver-jay: changed acceptance criteria
- 2026-12-06T09:23:10Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T09:24:21Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T09:24:32Z witty-silver-jay cold-read → todo
- 2026-12-06T09:24:35Z witty-silver-jay: renumbered from TASK-XY3D22
