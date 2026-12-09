---
title: 'cold-read: two at once in one worktree leave a ticket half-moved'
status: planning
created: 2026-12-09
moved_from: TASK-T5RC4G
---

## Description

Running two `chitty cold-read` commands at the same time in the same plan worktree (one per ticket, backgrounded in one shell) failed: one with `fatal: Unable to create .../index.lock: File exists`, the other with "TASK-X is planning in this checkout, not cold-read". It left a commit with the ticket at `status: cold-read` and a staged change setting it back to `planning`, which I had to find and commit by hand. Cost: about five minutes of diagnosis.

Suggested fix: cold-read should take a per-worktree lock (or wait on Git's index lock) so a second run waits or fails before it changes anything. A failed run should roll back its own commit, not leave a staged revert.

Also seen: `chitty land` in a plan worktree printed `warning: cannot write call log: [Errno 2] No such file or directory` after landing, probably because the worktree had just been removed.

## Notes

### 2026-12-09T21:08:19Z quick-white-gannet

Suggestion origin: chitty

## History

- 2026-12-09T21:08:18Z quick-white-gannet → backlog
- 2026-12-09T21:08:19Z quick-white-gannet: changed notes
- 2026-12-09T21:18:38Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-T5RC4G
- 2026-12-09T21:26:56Z quick-white-gannet to-plan → planning
