---
title: Cold-reader agent should run from the checkout it is given
status: dropped
created: 2026-12-07
moved_from: TASK-TNSN28
---

## Description

In a planning session on 2026-12-05, the Haiku cold-reader agent (.claude/agents/cold-reader.md) was told to work in a plan worktree. It ran `chitty guide cold-read <ID>` in the main checkout anyway and failed with "no task", because the new ticket existed only on the plan branch. It worked only after a resend with an explicit `cd <worktree>`. Fix: have the cold-reader prompt say to run every command from the checkout named in its prompt (or its cwd), never the main checkout. Cost: one wasted round trip.

## Notes

### 2026-12-07T21:40:18Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Superseded: TASK-10383 lets `chitty guide cold-read` find branch-only tickets, and TASK-10366 deletes the hand-started cold-reader agent once TASK-10367 sets `cold_read_command`.

## History

- 2026-12-07T21:40:18Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-TNSN28
- 2026-12-07T22:16:59Z kind-ochre-toad: changed summary
- 2026-12-07T22:16:59Z kind-ochre-toad backlog → dropped
