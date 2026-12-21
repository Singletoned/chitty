---
title: Plan prompt says tmp/ is ignored but taidy does not ignore it
status: dropped
created: 2026-12-21
provisional: true
---

## Description

The plan-loop prompt tells planners to put scratch files in the worktree's ignored tmp/, but taidy's .gitignore only has \*.tmp, so chitty land refused with 'uncommitted changes: tmp/...' and I had to delete scratch files by hand. Either chitty init/guide setup should add tmp/ to .gitignore, or the prompt should not claim tmp/ is ignored.

## Notes

### 2026-12-21T20:41:51Z quick-zinc-ibis

Suggestion origin: taidy

## Summary

Already fixed by TASK-10535 (plan worktree `tmp/` is ignored).

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:50Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:50Z quick-zinc-ibis backlog → dropped
