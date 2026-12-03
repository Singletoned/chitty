---
title: "Detached worktrees: add to `chitty worktree`"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
depends_on:
  - TASK-10282
created: 2026-12-03
moved_from: TASK-KM9SDF
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`chitty worktree` makes worktrees on `task-`, `plan/` and `hotfix/` branches. Scripts and guides also make temporary detached worktrees, which it cannot: `scripts/release.sh` and `scripts/mutate.py`, and the advice in `src/chitty/roles/setup.md` and `review.md`. Add a kind that does, at a chosen commit. To settle: whether the caller names it, whether setup runs every time (a merge-base checkout may be too old for it), and how it is removed.

## History

- 2026-12-03T15:33:06Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-KM9SDF
- 2026-12-03T16:09:53Z plan-loop: changed description
- 2026-12-03T23:24:37Z plan-loop: changed owner
- 2026-12-03T23:24:37Z plan-loop to-plan → planning
