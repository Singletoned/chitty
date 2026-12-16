---
title: Allow reuse of detached review worktrees
status: dropped
created: 2026-12-16
provisional: true
---

## Description

Running chitty worktree detached twice for the same name fails with worktree directory already exists instead of reporting its existing path; this complicates retrying or scripting review fault injection.

## Notes

### 2026-12-16T20:55:00Z golden-white-urchin

Suggestion origin: make-mate

## Summary

Duplicate of `TASK-10477` (`worktree detached` reuse: print the path), already todo.

## History

- 2026-12-16T20:54:59Z golden-white-urchin → backlog
- 2026-12-16T20:55:00Z golden-white-urchin: changed notes
- 2026-12-16T20:58:14Z golden-white-urchin: changed summary
- 2026-12-16T20:58:14Z golden-white-urchin backlog → dropped
