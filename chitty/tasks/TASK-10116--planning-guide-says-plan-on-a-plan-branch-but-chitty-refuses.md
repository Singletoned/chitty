---
title: Planning guide says plan on a plan/ branch, but Chitty refuses when the ticket was last committed on its task branch
status: planning
created: 2026-11-28
---

## Description

In echonomicon, TASK-N82DP6 had been returned to to-plan by a worker on branch task-n82dp6. `chitty edit TASK-N82DP6 -s planning` in the main checkout failed with "latest committed version is on branch task-n82dp6; run Chitty in worktree .worktrees/task-n82dp6". `chitty guide plan` says to claim in the main checkout and plan on a plan/ branch, so the planner had to improvise and plan on the task branch, then fast-forward main. Suggest: have `chitty guide plan` (or the error) say what to do for a ticket sent back to to-plan from a task branch, e.g. plan in that worktree and fast-forward main. Also, the 3-cold-reads warning counted reads from the earlier planner, which is misleading for a re-plan after a worker bounce.

## Notes

Suggestion origin: echonomicon

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:07Z mellow-pearl-adder: changed notes
- 2026-11-28T20:05:50Z mellow-pearl-adder backlog → planning
