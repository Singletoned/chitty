---
title: Consistent ticket filters across commands (parent)
status: done
labels:
  - parent
priority: medium
depends_on:
  - TASK-10512
  - TASK-10525
  - TASK-10526
  - TASK-10527
  - TASK-10528
created: 2026-12-16
moved_from: TASK-J9SXCK
---

## Description

Grouping ticket, with no work of its own. The person wants one filter vocabulary wherever Chitty selects tickets (decided 2026-12-17): `@name` wherever an owner is given, `+name` wherever a label is given, and owner and label filters on every command that picks or lists tickets (`chitty list`, `chitty next`, `chitty run`, and the MCP `list` and `next` tools).

Children (label `epic:TASK-10513`):

- `TASK-10524`: label short form `+name` (done).
- `TASK-10526`: `--owner` and MCP `owner` accept `@name`.
- `TASK-10527`: `next`, `run` and MCP `next` filter by label.
- `TASK-10512`: `chitty next --owner human` gives the person their next ticket.
- `TASK-10528`: `chitty list --owner human` replaces `--needs-human`.
- `TASK-10525`: positional filter tokens (`chitty list @human +bug`).

When every child is `done` or `dropped`, move this ticket to `backlog` and close it with `chitty edit TASK-10513 -s done --summary "<what shipped>"`.

## Notes

### 2026-12-18T08:45:44Z plan-loop

Plan loop could not prepare the worktree:
Error: branch plan/loop-task-10513 already exists

### 2026-12-18T15:06:08Z brisk-khaki-eel

All children are done. The block was a leftover plan-loop branch from the previous session, now removed.

## Summary

One filter vocabulary wherever Chitty selects tickets: `@name` for owners and `+name` for labels, including positional tokens (`chitty list @human +bug`); label filters on `next`, `run` and MCP `next`; `--owner human` on `list` and `next`, replacing `--needs-human`.

## History

- 2026-12-16T20:54:34Z golden-white-urchin → backlog
- 2026-12-16T20:54:36Z golden-white-urchin: changed notes
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-J9SXCK
- 2026-12-17T10:16:51Z golden-white-urchin: changed title, labels, priority, description
- 2026-12-17T10:16:51Z golden-white-urchin backlog → to-plan
- 2026-12-17T10:45:42Z golden-white-urchin: changed description
- 2026-12-17T11:42:01Z plan-loop: changed owner
- 2026-12-17T11:42:01Z plan-loop to-plan → planning
- 2026-12-17T11:43:06Z plan-loop: changed description
- 2026-12-17T11:43:08Z plan-loop planning → cold-read
- 2026-12-17T11:43:36Z plan-loop: cold read
- 2026-12-17T11:43:37Z plan-loop cold-read → planning
- 2026-12-17T11:43:44Z plan-loop: changed description
- 2026-12-17T11:43:45Z plan-loop planning → cold-read
- 2026-12-17T12:00:35Z plan-loop: cold read
- 2026-12-17T12:00:38Z plan-loop cold-read → planning
- 2026-12-17T12:09:57Z plan-loop: replaced notes; changed owner, dependencies
- 2026-12-17T12:09:57Z plan-loop planning → to-plan
- 2026-12-18T08:45:43Z plan-loop: changed owner
- 2026-12-18T08:45:43Z plan-loop to-plan → planning
- 2026-12-18T08:45:44Z plan-loop: changed owner, notes
- 2026-12-18T08:45:44Z plan-loop planning → blocked
- 2026-12-18T15:06:08Z brisk-khaki-eel: changed notes
- 2026-12-18T15:06:08Z brisk-khaki-eel blocked → backlog
- 2026-12-18T15:06:11Z brisk-khaki-eel: changed summary
- 2026-12-18T15:06:11Z brisk-khaki-eel backlog → done
