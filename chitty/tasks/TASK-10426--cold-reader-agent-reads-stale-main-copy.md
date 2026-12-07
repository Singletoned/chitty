---
title: cold-reader agent reads stale main copy
status: dropped
created: 2026-12-07
moved_from: TASK-W9FM4J
---

## Description

Planning TASK-10389 in a plan worktree, the Claude `cold-reader` agent (given only the ticket ID, as `.claude/agents/cold-reader.md` says) ran `chitty guide cold-read` from the main checkout and read the old ticket text there, not the rewritten text in the plan worktree. Its whole report was about problems the rewrite had already fixed, so I had to pay for a second read. Fix: have the agent definition pass the worktree path, or have `chitty guide cold-read <ID>` print the path of the newest copy on any branch (as `chitty list --all` already finds) and tell the reader to read that one.

## Notes

### 2026-12-07T21:40:23Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Superseded: TASK-10383 lets `chitty guide cold-read` find branch-only tickets, and TASK-10366 deletes the hand-started cold-reader agent once TASK-10367 sets `cold_read_command`.

## History

- 2026-12-07T21:40:23Z kind-ochre-toad → backlog
- 2026-12-07T21:40:23Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-W9FM4J
- 2026-12-07T22:17:03Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:03Z kind-ochre-toad backlog → dropped
