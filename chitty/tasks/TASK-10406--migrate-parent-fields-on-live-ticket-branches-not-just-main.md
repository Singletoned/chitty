---
title: Migrate parent fields on live ticket branches, not just main
status: dropped
created: 2026-12-07
moved_from: TASK-KGW2J3
---

## Description

In taidy with chitty 0.10.0, `chitty init --autocommit` in the main checkout migrated `parent:` to `epic:<ID>` labels on `main` only. Afterwards, `chitty list` still failed with `task-15:chitty/tasks/TASK-15--....md: parent was replaced by epic:<ID> labels; run chitty init in the main checkout to migrate`. The `task-15:` prefix meant it was reading the ticket's branch. The suggested fix was the command that had just run, so the advice went in a circle. Running `chitty init` in the linked worktree is refused. The live branches `task-15` and `task-1`, both with worktrees, had to be migrated by hand with a script that copied init's edit: remove `parent: X` and append `- epic:X` to `labels`.

Suggested fix: when `chitty init` migrates, it should also migrate the task files on each live ticket branch or worktree and commit there. Or, if that is skipped, the error should name the branch and give a command that works on it. Also consider whether reading a branch's legacy `parent:` field should be a hard error that blocks `chitty list` for every ticket.

## Notes

### 2026-12-07T21:40:23Z kind-ochre-toad

Suggestion origin: taidy

## Summary

Only hit in the one-off 0.10 to 0.11 `parent` migration; not worth building now.

## History

- 2026-12-07T21:40:23Z kind-ochre-toad → backlog
- 2026-12-07T21:40:23Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-KGW2J3
- 2026-12-07T22:17:30Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:30Z kind-ochre-toad backlog → dropped
