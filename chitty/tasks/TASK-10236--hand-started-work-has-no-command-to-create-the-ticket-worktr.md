---
title: Hand-started work has no command to create the ticket worktree
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-02
---

## Description

chitty guide work says to stay inside the ticket's worktree, but when an agent starts a ticket by hand (not under chitty run) no worktree exists and no command creates one. In tiro (TASK-1) I had to guess the branch name (task/TASK-1) and location (.worktrees/TASK-1) with git worktree add. A 'chitty start <ID>' (or the guide naming the runner's convention) would prevent the mismatch.

## Notes

### 2026-12-02T15:48:28Z kind-ebony-gannet

Suggestion origin: tiro

### 2026-12-02T21:33:38Z upbeat-coral-stoat

Decided by the person, 2026-12-02: one command creates every worktree, whether a ticket, `plan/` or `hotfix/` worktree. A parameter chooses which kind. The command creates the branch and worktree in the runner's place and naming, then runs the configured `setup` (here `make install`, which takes 1.5 seconds), so the worktree is ready to use.

Evidence that the lack of this command causes shortcuts:
- A Claude session symlinked the main checkout's `.venv` into a `hotfix/` worktree instead of running `make install`. `make format` then re-pointed the main checkout's `chitty` at the worktree. The guard is now in the Makefile (commit `77f8bbd74`), but the person's point stands: shortcuts mean the right path is not easy enough.
- Inbox suggestion "Cold-reader agent fails in plan worktrees without `.venv`" (01e61283546644baa77bcaceb689eeae): plan-loop worktrees get no setup, so `.venv/bin/chitty` is missing there.

## History

- 2026-12-02T15:48:27Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:28Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:06Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T17:14:23Z kind-ebony-gannet: changed labels
- 2026-12-02T21:33:38Z upbeat-coral-stoat: changed notes
- 2026-12-03T13:04:47Z plan-loop: changed owner
- 2026-12-03T13:04:47Z plan-loop to-plan → planning
