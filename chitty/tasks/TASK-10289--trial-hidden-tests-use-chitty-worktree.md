---
title: 'Trial hidden tests: use `chitty worktree`'
status: dropped
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-KGBG39
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`scripts/worker_trial/hidden_tests.py` makes a detached worktree of the trial branch in a temporary directory, in the trial clone, and runs the clone's Python against it. Use the detached kind instead. It needs no setup today, and the command puts worktrees in `.worktrees/`.

## Summary

Dropped by the person, 2026-12-03: TASK-10266 removes the worker trial scripts this would change.

## History

- 2026-12-03T15:33:13Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-KGBG39
- 2026-12-03T16:09:37Z plan-loop: changed summary
- 2026-12-03T16:09:37Z plan-loop to-plan → dropped
