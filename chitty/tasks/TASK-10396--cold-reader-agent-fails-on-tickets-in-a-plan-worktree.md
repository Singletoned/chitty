---
title: Cold-reader agent fails on tickets in a plan worktree
status: dropped
created: 2026-12-07
moved_from: TASK-EFXHMB
---

## Description

The plan guide says to plan in the worktree that chitty worktree plan makes, so new tickets exist only on the plan branch until chitty land. But .claude/agents/cold-reader.md tells the reader to run chitty guide cold-read <ID> in the main checkout (first path of git worktree list). On 2026-12-06, all five cold reads of new tickets (TASK-Z8H9Z8 and others, branch plan/empty-queue-visibility) failed with: Error: no task TASK-Z8H9Z8 in .../chitty/chitty/tasks. Each cost an agent spawn and a rerun. Fix: have chitty guide cold-read find a ticket on any branch (as chitty list --all --search already reads each ticket's newest copy on any branch) and print the worktree path to read in, or have the agent definition take the worktree path.

## Notes

### 2026-12-07T21:40:15Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Superseded: TASK-10383 lets `chitty guide cold-read` find branch-only tickets, and TASK-10366 deletes the hand-started cold-reader agent once TASK-10367 sets `cold_read_command`.

## History

- 2026-12-07T21:40:15Z kind-ochre-toad → backlog
- 2026-12-07T21:40:15Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-EFXHMB
- 2026-12-07T22:16:52Z kind-ochre-toad: changed summary
- 2026-12-07T22:16:52Z kind-ochre-toad backlog → dropped
