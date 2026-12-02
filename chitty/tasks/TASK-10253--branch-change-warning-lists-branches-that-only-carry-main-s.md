---
title: Branch-change warning lists branches that only carry main's copy
status: dropped
labels:
  - bug
  - epic:TASK-376
created: 2026-12-02
---

## Description

Editing TASK-685 in its own worktree (.worktrees/task-685, branch task-685, newest copy there) printed 11 'TASK-685 also changed on <ref> (status there: todo); merge or rebase it now' warnings: refs/heads/main plus ten plan/loop-task-\* and task-\* branches. None of those branches edited TASK-685; they forked from main after main's last edit of it, so they only carry main's stale copy. The warning should list a ref only when that ref changed the ticket since the merge base with the current branch. Cost: a screen of false warnings that hide the one real divergence (main says todo, the branch says backlog/to-plan).

## Notes

### 2026-12-02T15:48:36Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

Folded into TASK-376 as an edge case (see the note there).

## History

- 2026-12-02T15:48:36Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:36Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:01Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:04Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:26Z kind-ebony-gannet: changed summary
- 2026-12-02T18:10:26Z kind-ebony-gannet backlog → dropped
