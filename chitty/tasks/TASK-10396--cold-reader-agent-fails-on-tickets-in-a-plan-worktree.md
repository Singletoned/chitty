---
title: Cold-reader agent fails on tickets in a plan worktree
status: backlog
created: 2026-12-07
moved_from: TASK-EFXHMB
---

## Description

The plan guide says to plan in the worktree that chitty worktree plan makes, so new tickets exist only on the plan branch until chitty land. But .claude/agents/cold-reader.md tells the reader to run chitty guide cold-read <ID> in the main checkout (first path of git worktree list). On 2026-12-06, all five cold reads of new tickets (TASK-Z8H9Z8 and others, branch plan/empty-queue-visibility) failed with: Error: no task TASK-Z8H9Z8 in .../chitty/chitty/tasks. Each cost an agent spawn and a rerun. Fix: have chitty guide cold-read find a ticket on any branch (as chitty list --all --search already reads each ticket's newest copy on any branch) and print the worktree path to read in, or have the agent definition take the worktree path.

## Notes

### 2026-12-07T21:40:15Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:15Z kind-ochre-toad → backlog
- 2026-12-07T21:40:15Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-EFXHMB
