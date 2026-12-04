---
title: Plan loop cannot plan tickets whose newest copy is on their own branch
status: planning
created: 2026-12-04
---

## Description

On 2026-12-03 scripts/plan_loop.py crashed with a traceback. It claimed TASK-685, which is to-plan on main, but a worker had sent it back to to-plan on its own branch task-685, with implementation commits there. So chitty edit from main refused with 'latest committed version is on branch task-685'. Commit 815668d2f makes the loop skip such tickets (chitty list --json gives them a branch field) and print them to stderr. They are never planned automatically, though. Option: run the planning session in the ticket's own worktree instead of a plan/loop-\* branch. Landing then has to work differently, because chitty land expects a plan/ branch.

## Notes

### 2026-12-04T20:05:30Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:30Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:20Z sunny-fawn-kestrel backlog → planning
