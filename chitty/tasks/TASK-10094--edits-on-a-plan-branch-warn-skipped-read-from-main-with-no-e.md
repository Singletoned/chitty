---
title: 'Edits on a `plan/` branch warn "skipped: read from main" with no explanation'
status: dropped
created: 2026-11-28
---

## Description

Every `chitty edit` run in a `plan/` worktree of sump printed `<path>: warning: skipped: read from main`, and `chitty list` in that worktree showed main's pre-edit state. The edits themselves were applied and committed on the branch. The warning does not say what was skipped or why, and it reads like a failure. Prevention: say what was skipped (for example "status preview uses main"), or drop the warning when the edit succeeded.

## Notes

Suggestion origin: sump

## Summary

Duplicate of `TASK-10066`.

## History

- 2026-11-28T13:02:01Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:02Z mellow-pearl-adder: changed notes
- 2026-11-28T19:36:50Z mellow-pearl-adder: changed summary
- 2026-11-28T19:36:50Z mellow-pearl-adder backlog → dropped
