---
title: cold-reader agent assumes .venv in plan worktrees
status: dropped
labels:
  - bug
created: 2026-12-02
---

## Description

The `cold-reader` agent (`.claude/agents/cold-reader.md`) ran `.venv/bin/chitty guide cold-read TASK-70` inside the plan worktree `.worktrees/plan-loop-task-70`, which has no `.venv`, got exit 127 and stopped, costing a full round trip. AGENTS.md says to use the main checkout `.venv/bin/chitty`. The agent prompt should use that path (or rely on PATH set by the planner) so cold reads in plan-loop worktrees work first time.

## Notes

### 2026-12-02T15:48:29Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

Merged into TASK-10069 (cold reads in plan worktrees).

## History

- 2026-12-02T15:48:29Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:29Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:48Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:41Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:34Z kind-ebony-gannet: changed summary
- 2026-12-02T18:10:34Z kind-ebony-gannet to-plan → dropped
