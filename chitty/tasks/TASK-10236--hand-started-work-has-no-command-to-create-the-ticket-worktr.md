---
title: Hand-started work has no command to create the ticket worktree
status: to-plan
labels:
  - epic:TASK-10260
created: 2026-12-02
---

## Description

chitty guide work says to stay inside the ticket's worktree, but when an agent starts a ticket by hand (not under chitty run) no worktree exists and no command creates one. In tiro (TASK-1) I had to guess the branch name (task/TASK-1) and location (.worktrees/TASK-1) with git worktree add. A 'chitty start <ID>' (or the guide naming the runner's convention) would prevent the mismatch.

## Notes

### 2026-12-02T15:48:28Z kind-ebony-gannet

Suggestion origin: tiro

## History

- 2026-12-02T15:48:27Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:28Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:06Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T17:14:23Z kind-ebony-gannet: changed labels
