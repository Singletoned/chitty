---
title: 'Plan loop: do not resume records whose ticket has left planning'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-YJXBST
---

## Description

`resume_answered` in `src/chitty/planning.py` resumes every record with `answers`, `feedback` or a legacy `summary`, whatever the ticket's status. After moving the old `var/plan-loop/` records, 4 of 15 belonged to tickets already `done`, `backlog` or `todo`; each would have cost a full Opus session in a stale worktree just to rewrite a summary nobody will see. Skip (or delete) records whose ticket is not `planning` or `to-approve`.

## Notes

### 2026-12-07T21:40:15Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:14Z kind-ochre-toad → backlog
- 2026-12-07T21:40:15Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-YJXBST
- 2026-12-07T22:20:48Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:48:41Z plan-loop: changed owner
- 2026-12-07T23:48:41Z plan-loop to-plan → planning
