---
title: Explain the main-checkout requirement for Backlog.md imports
status: dropped
created: 2026-11-28
---

## Description

In a clean plan worktree with committed chitty.toml, chitty import backlog-md resolved configuration from the main checkout and said no Chitty configuration, despite the worktree having it. Document that bootstrap migrations must use a standalone checkout or support importing against the current worktree explicitly.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/sump

## Summary

Covered by `TASK-10127` (first-time `init` and `import` in a worktree when `main` has no Chitty config).

## History

- 2026-11-28T13:02:07Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:07Z mellow-pearl-adder: changed notes
- 2026-11-28T20:23:52Z mellow-pearl-adder: changed summary
- 2026-11-28T20:23:52Z mellow-pearl-adder backlog → dropped
