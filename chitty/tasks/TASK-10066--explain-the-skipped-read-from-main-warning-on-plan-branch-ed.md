---
title: "Explain the 'skipped: read from main' warning on plan-branch edits"
status: dropped
created: 2026-11-27
---

## Description

On a plan/ branch worktree, every `chitty edit <id> -s cold-read` or `-s todo` printed '<path>: warning: skipped: read from main' (2026-11-26, plan/triage-2026-11-26, tickets TASK-571, TASK-652). It does not say what was skipped (the check warnings?) or whether the planner must do anything, so a planner cannot tell if the guide's 'moving to cold-read shows its chitty check warnings' still holds on a branch. Say what was skipped and why, or run the check on the branch copy.

## Notes

Suggestion origin: chitty

## Summary

Covered by `TASK-10095` criterion 2 (no `skipped: read from main` on a planning branch).

## History

- 2026-11-27T08:49:02Z mellow-amber-wren → backlog
- 2026-11-27T08:49:03Z mellow-amber-wren: changed notes
- 2026-11-28T19:40:46Z mellow-pearl-adder: changed summary
- 2026-11-28T19:40:46Z mellow-pearl-adder backlog → dropped
