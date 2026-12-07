---
title: 'Runner: make worktrees through one path'
status: dropped
labels:
  - epic:TASK-10260
  - owner:plan-loop
created: 2026-12-03
moved_from: TASK-HCHKHE
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`_run_ticket` and `_land_pending` in `src/chitty/run.py` call `_worktree` directly, while `chitty worktree` uses `create_worktree`, which calls the same `_worktree` and then `_setup`. Decide whether the runner can share more of `create_worktree`. Its rebase (work) or merge preparation (review) comes between making the worktree and running setup, and it already holds the run lock, so the shared `_worktree` may be enough. Drop this if so.

## Summary

I recommend dropping this ticket. Your decision that everything uses one path already holds for ticket worktrees in the code under `src/`: the runner and `chitty worktree task` both make or reuse them with the same function, `_worktree` in `src/chitty/run.py`, and run the same `_setup`.
What `create_worktree` adds around that cannot simply be shared: the runner already holds the lock, must rebase before setup, and must land `done` tickets, which `create_worktree` refuses.
Merging them would need extra parameters and would remove little code.

## History

- 2026-12-03T15:33:17Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-HCHKHE
- 2026-12-03T23:23:44Z plan-loop: changed owner
- 2026-12-03T23:23:44Z plan-loop to-plan → planning
- 2026-12-04T09:11:42Z human: changed summary
- 2026-12-04T09:11:42Z human planning → dropped
