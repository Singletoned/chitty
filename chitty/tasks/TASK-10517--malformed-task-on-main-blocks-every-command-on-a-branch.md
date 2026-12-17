---
title: Malformed task on `main` blocks every command on a branch
status: planning
labels:
  - bug
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-QQDN9X
---

## Description

From spend-model (inbox suggestion, 2026-12-15). In a worktree on a feature branch, `chitty list` (and so `chitty add`) failed with:

    Error: main:chitty/tasks/TASK-54--....md: unknown frontmatter key 'owner'; parent was replaced by epic:<ID> labels; on the main branch run chitty init, on another branch rebase onto the main branch

The bad file was read from `main:`, not the working tree, and the agent could not rebase a feature branch without asking. So an agent that found a bug mid-task could not record a ticket at all.

Suggestions: (1) let `chitty add` and read-only commands work despite unrelated malformed tasks, warning instead of failing; (2) when the bad file is on `main`, say that `chitty init` must run on `main` and that this branch can carry on meanwhile; (3) do not require a rebase just to add a ticket.

## Notes

### 2026-12-16T20:58:54Z golden-white-urchin

Triage: check first whether `TASK-10455` and `TASK-10456` (legacy owner reads, both done) already fix this, and which Chitty version spend-model runs.

## History

- 2026-12-16T20:55:22Z golden-white-urchin → backlog
- 2026-12-16T20:58:54Z golden-white-urchin: changed labels, priority, notes
- 2026-12-16T20:58:54Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QQDN9X
- 2026-12-17T11:12:23Z plan-loop: changed owner
- 2026-12-17T11:12:23Z plan-loop to-plan → planning
