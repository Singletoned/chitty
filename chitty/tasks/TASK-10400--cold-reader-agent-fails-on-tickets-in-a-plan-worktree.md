---
title: Cold-reader agent fails on tickets in a plan worktree
status: dropped
created: 2026-12-07
moved_from: TASK-FFNDG2
---

## Description

The `.claude/agents/cold-reader.md` agent always runs `chitty guide cold-read <ID>` in the main checkout. Tickets drafted in a `chitty worktree plan` worktree (as `chitty guide plan` says to do) are not on `main` yet, so the guide fails with `no task <ID> in .../chitty/tasks` and the reader stops. On 2026-12-05, six of seven parallel cold reads failed this way, wasting a round. Running the guide in the plan worktree works and the guide already names the worktree. Fix: have the agent run the guide in the checkout the prompt names, or the current directory, falling back to the main checkout; or have `chitty guide cold-read` find a ticket on any branch, as `chitty list --all --search` does.

## Notes

### 2026-12-07T21:40:21Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Superseded: TASK-10383 lets `chitty guide cold-read` find branch-only tickets, and TASK-10366 deletes the hand-started cold-reader agent once TASK-10367 sets `cold_read_command`.

## History

- 2026-12-07T21:40:21Z kind-ochre-toad → backlog
- 2026-12-07T21:40:21Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FFNDG2
- 2026-12-07T22:16:56Z kind-ochre-toad: changed summary
- 2026-12-07T22:16:56Z kind-ochre-toad backlog → dropped
