---
title: "Detached worktrees: add to `chitty worktree`"
status: to-plan
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10282
created: 2026-12-03
moved_from: TASK-KM9SDF
---

## Description

The person decided (2026-12-03): everything that creates a worktree should use `chitty worktree`. Needs planning.

`chitty worktree` makes worktrees on `task-`, `plan/` and `hotfix/` branches. Scripts and guides also make temporary detached worktrees, which it cannot: `scripts/release.sh`, `scripts/mutate.py` and `scripts/worker_trial/hidden_tests.py`, and the advice in `src/chitty/roles/setup.md` and `review.md`. Add a kind that does, at a chosen commit. To settle: whether the caller names it, whether setup runs every time (a merge-base checkout may be too old for it), and how it is removed.

## History

- 2026-12-03T15:33:06Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-KM9SDF
