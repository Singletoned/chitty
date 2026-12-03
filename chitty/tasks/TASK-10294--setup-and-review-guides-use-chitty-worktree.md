---
title: "Setup and review guides: use `chitty worktree`"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-SRVV2H
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`src/chitty/roles/setup.md` step 4 tells agents to run `git worktree add --detach`, and `src/chitty/roles/review.md` tells reviewers to make a temporary merge-base worktree. Say to use the detached kind. `README.md` ("run `make install` after creating a worktree") should say to use `chitty worktree`. Guides stay the same length or shorter. `TASK-10217` may replace the setup step with a command. Probably `untestable`. `TASK-10283` covers the general, work and plan guides; `TASK-567` the work guide's own-worktrees bullet.

## History

- 2026-12-03T15:33:20Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-SRVV2H
- 2026-12-03T23:33:24Z plan-loop: changed owner
- 2026-12-03T23:33:24Z plan-loop to-plan → planning
