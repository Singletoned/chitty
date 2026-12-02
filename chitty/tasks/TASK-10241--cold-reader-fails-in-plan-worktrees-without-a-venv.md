---
title: Cold-reader fails in plan worktrees without a .venv
status: dropped
created: 2026-12-02
---

## Description

Plan-loop worktrees (e.g. .worktrees/plan-loop-task-627) have no .venv, so a cold-reader agent running the repo-local chitty command as instructed got exit 127 and had to fall back to the main checkout's .venv/bin/chitty. Either the plan loop should put the main checkout's .venv/bin on PATH for planners and readers, or the cold-reader prompt should name the binary to use.

## Notes

### 2026-12-02T15:48:30Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

Junk: duplicate of TASK-10239 (cold-reader agent assumes `.venv` in plan worktrees).

## History

- 2026-12-02T15:48:30Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:30Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:07Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:07Z kind-ebony-gannet backlog → dropped
