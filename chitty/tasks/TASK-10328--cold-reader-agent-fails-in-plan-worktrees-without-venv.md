---
title: Cold-reader agent fails in plan worktrees without `.venv`
status: dropped
created: 2026-12-04
---

## Description

The cold-reader agent for TASK-10247, started in a fresh plan-loop worktree, ran `.venv/bin/chitty guide cold-read` and got exit 127 because plan worktrees have no `.venv`. It recovered by using the main checkout `.venv/bin/chitty`, at the cost of extra tool calls. Fix: have `.claude/agents/cold-reader.md` (or the plan-loop setup) point at the main checkout chitty, or create the venv in plan worktrees.

## Notes

### 2026-12-04T20:05:27Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Already fixed: `.claude/agents/cold-reader.md` runs the main checkout `.venv/bin/chitty` (commit 00a20ccd7).

## History

- 2026-12-04T20:05:27Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:27Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:37Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:37Z sunny-fawn-kestrel backlog → dropped
