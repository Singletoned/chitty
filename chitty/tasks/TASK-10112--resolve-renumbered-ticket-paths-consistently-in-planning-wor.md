---
title: Resolve renumbered ticket paths consistently in planning worktrees
status: dropped
created: 2026-11-28
---

## Description

On a `plan/` worktree after rebasing and renumbering provisional ticket `CIRCUIT-M4MM3V` to `CIRCUIT-137`, `chitty show CIRCUIT-137` returned the new file and correct path, but `chitty path CIRCUIT-137` said no such task, and `chitty list -s todo --search ...` omitted it. Checking the actual file path and fast-forwarding main worked. Make `show`, `path`, and `list` agree on the worktree view, or document which intentionally only sees main. Also consider calling out the rebase-before-renumber step in `chitty guide plan`: the runner advanced main during the cold read and the first renumber was rejected until rebased.

## Notes

Suggestion origin: circuitry

## Summary

Covered by `TASK-10095` criterion 2 (`list` reads the planning-branch copy).

## History

- 2026-11-28T13:02:05Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
- 2026-11-28T19:40:48Z mellow-pearl-adder: changed summary
- 2026-11-28T19:40:48Z mellow-pearl-adder backlog → dropped
