---
title: Land `hotfix/` branches with `chitty land`
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-03
moved_from: TASK-R3RR4J
---

## Description

Found in the `TASK-10260` review (2026-12-03). Needs planning.

`chitty worktree hotfix <name>` makes a hotfix branch, but `chitty land` refuses it (`landing requires a plan/ or task- branch`, `src/chitty/land.py`). So people and agents rebase, run the checks and fast-forward `main` by hand, which is the step that failed unnoticed on ticket branches before `TASK-10075`.

Land a `hotfix/` branch through the runner's steps in `_land_locked` (`src/chitty/run.py`): rebase, config and protected-path guards, setup, landing check, fast-forward, then remove the worktree and branch. To settle: `_land_locked` is tied to a `done` ticket and adds `Task:` trailers, so decide what to share. Then shorten the hand-landing sentence in `src/chitty/guide.md`.

## History

- 2026-12-03T20:26:13Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-R3RR4J
- 2026-12-04T09:26:10Z plan-loop: changed owner
- 2026-12-04T09:26:10Z plan-loop to-plan → planning
