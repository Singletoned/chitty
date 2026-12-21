---
title: "Joined work session: hold the ticket's lock"
status: backlog
labels:
  - bug
depends_on:
  - TASK-10606
created: 2026-12-21
moved_from: TASK-T48RRM
---

## Description

When a ticket has no planning record, `chitty join <ID>` opens its last work session in the ticket's worktree (`join_session` in `src/chitty/planning.py`). It holds no lock while that session is open, so `chitty run` can start an agent on the same ticket in the same worktree.

`TASK-10606` makes joined planning sessions hold the ticket's run lock. The same could be done here. Found while planning `TASK-10606`, by reading the code; not seen in practice.

## History

- 2026-12-21T23:05:27Z plan-loop → backlog
- 2026-12-21T23:11:50Z plan-loop: renumbered from TASK-T48RRM
