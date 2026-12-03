---
title: "Release script: use `chitty worktree`"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-R77BFM
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`scripts/release.sh` runs `git worktree add --detach` on `.worktrees/release` at `main`, then `make install`. Use the detached kind instead. The script sets `UV_PROJECT_ENVIRONMENT` and unsets `VIRTUAL_ENV` before its `make install`, so check what environment `setup` would get.

## History

- 2026-12-03T15:33:08Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-R77BFM
- 2026-12-03T23:27:30Z plan-loop: changed owner
- 2026-12-03T23:27:30Z plan-loop to-plan → planning
