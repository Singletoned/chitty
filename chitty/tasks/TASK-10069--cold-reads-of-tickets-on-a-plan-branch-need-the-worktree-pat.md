---
title: Cold reads of tickets on a plan branch need the worktree path
status: planning
labels:
  - epic:TASK-376
owner: plan-loop
created: 2026-11-27
---

## Description

Planning on a plan/ worktree as the guide says, new tickets exist only on that branch. The cold-reader agent is given only the ticket ID and runs Chitty in the main checkout, where the ticket does not exist; I had to add the worktree path and the main checkout chitty binary to every reader prompt. Prevention: have `chitty guide cold-read <ID>` print the worktree that holds the ticket (or the cd line), so the ID alone is enough. Seen 2026-11-26 cold-reading TASK-604 and three new tickets.

## Notes

Suggestion origin: chitty

### 2026-12-02T18:10:38Z kind-ebony-gannet

Merged in TASK-10239 (2026-12-02, decided by the person): plan worktrees have no `.venv`, so a cold reader told to run `.venv/bin/chitty` got exit 127 (`.claude/agents/cold-reader.md`). Scope: `chitty guide cold-read <ID>` tells the reader both the worktree that holds the ticket and the Chitty command to run there.

## History

- 2026-11-27T08:49:06Z mellow-amber-wren → backlog
- 2026-11-27T08:49:07Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:47Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:19Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T18:10:38Z kind-ebony-gannet: changed notes
- 2026-12-03T09:05:43Z plan-loop: changed owner
- 2026-12-03T09:05:43Z plan-loop to-plan → planning
