---
title: Prepare a hand review as `chitty run` does
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-03
moved_from: TASK-A2QE7V
---

## Description

Found in the `TASK-10260` review (2026-12-03). Needs planning.

Before a review agent starts, `_prepare_review` (`src/chitty/run.py`) blocks a dirty worktree, rebases onto `main`, and fails the review if the branch changes the config, the managed `AGENTS.md` block or protected files. The runner then runs setup and check. A reviewer started by hand gets none of this: `chitty worktree task <ID>` reuses the branch and runs setup. The reviewer may pass code that then conflicts, or is refused, when `chitty land` runs.

To settle: which parts `chitty worktree task` should do for a `review` ticket. `_prepare_review` may start an agent for conflicts and moves the ticket's status; by hand it may be enough to stop and report. Related: `TASK-10288` (one path for runner worktrees).

## History

- 2026-12-03T20:26:19Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-A2QE7V
- 2026-12-03T23:34:46Z plan-loop: changed owner
- 2026-12-03T23:34:46Z plan-loop to-plan → planning
