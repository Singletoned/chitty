---
title: cold-reader agent cannot read branch-only tickets
status: dropped
created: 2026-12-07
moved_from: TASK-ADJKYE
---

## Description

`.claude/agents/cold-reader.md` tells the reader to run `.venv/bin/chitty guide cold-read <ID>` in the main checkout. A ticket a planner adds in a plan worktree has a provisional ID and exists only on that branch until landing, so the guide fails with `no task TASK-KN3AWN in .../chitty/tasks` (seen 2026-12-06 planning TASK-10185: four Haiku reads failed, one also would have read the stale `main` copy of an edited ticket). Cost: four wasted agent runs and a restart. Fix: either have `chitty guide cold-read` find the newest copy on any branch (as `chitty list --all` does), or tell the agent to run it in the checkout where the ticket is `cold-read`, as the Pi trial note in `AGENTS.md` already says.

## Notes

### 2026-12-07T21:40:15Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Superseded: TASK-10383 lets `chitty guide cold-read` find branch-only tickets, and TASK-10366 deletes the hand-started cold-reader agent once TASK-10367 sets `cold_read_command`.

## History

- 2026-12-07T21:40:15Z kind-ochre-toad → backlog
- 2026-12-07T21:40:15Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-ADJKYE
- 2026-12-07T22:16:49Z kind-ochre-toad: changed summary
- 2026-12-07T22:16:49Z kind-ochre-toad backlog → dropped
