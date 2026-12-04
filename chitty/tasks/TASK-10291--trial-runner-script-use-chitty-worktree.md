---
title: 'Trial runner script: use `chitty worktree`'
status: dropped
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-Q746B3
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`scripts/worker_trial/run_trial.sh` runs `git worktree add ".worktrees/$branch" "$branch"` in the trial clone to reset a ticket on its branch to `todo`. Use `chitty worktree task "$ticket"`, which has landed. Check that it works for the trial clone's ticket statuses: it refuses `done`, which a landed ticket has, and it runs `setup`.

## Summary

Dropped by the person, 2026-12-03: TASK-10266 removes the worker trial scripts this would change.

## History

- 2026-12-03T15:33:15Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-Q746B3
- 2026-12-03T16:09:41Z plan-loop: changed summary
- 2026-12-03T16:09:41Z plan-loop to-plan → dropped
