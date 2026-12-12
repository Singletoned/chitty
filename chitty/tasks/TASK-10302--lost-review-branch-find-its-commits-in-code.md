---
title: 'Lost review branch: find its commits in code'
status: planning
labels:
  - epic:TASK-10260
  - owner:plan-loop
created: 2026-12-03
moved_from: TASK-AGY87G
---

## Description

Found in the `TASK-10260` review (2026-12-03).

`src/chitty/roles/repair.md` asks a repair agent to search reflogs, other worktrees and `git log --all` for commits with the ticket's `Task:` trailer, then reset the branch. These are fixed Git steps. Chitty adds the trailer only on landing (`git.add_task_trailers` in `_land_locked`), so an unlanded branch normally has none and the search may find nothing: check that first, and fix or delete the advice.

## Notes

### 2026-12-11T23:37:43Z witty-amber-marten

Backlog triage 2026-12-11, agreed with the person: still valid: `src/chitty/roles/repair.md` line 6 still advises searching for `Task:` trailers.

## History

- 2026-12-03T20:26:26Z plan-loop → backlog
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-AGY87G
- 2026-12-11T23:37:43Z witty-amber-marten: changed notes
- 2026-12-11T23:37:43Z witty-amber-marten backlog → to-plan
- 2026-12-12T11:13:41Z plan-loop: changed owner
- 2026-12-12T11:13:41Z plan-loop to-plan → planning
