---
title: "Mutation script: use `chitty worktree`"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-RBTG5P
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`scripts/mutate.py` runs `git worktree add --detach` on `.worktrees/mutate-<time>` at `main`, then `make install`. Use the detached kind instead; it runs `setup`.

## History

- 2026-12-03T15:33:10Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-RBTG5P
- 2026-12-03T23:30:32Z plan-loop: changed owner
- 2026-12-03T23:30:32Z plan-loop to-plan → planning
