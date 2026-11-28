---
title: Run tickets in `cold-read` as `chitty run` jobs
status: backlog
labels:
  - epic:TASK-259
depends_on:
  - TASK-268
created: 2026-11-11
---

## Description

- Mode `cold-read` picks tickets in status `cold-read`, with the usual run lock.
- Create branch `cold-read/<id>/<n>` from `main` (`<n>` is the next free number) in `.worktrees/cold-read-<id>`, run `setup`, then the agent with `chitty guide cold-read <ID>` as `{prompt}`. A command without `{prompt}` fails with a clear error for this mode.
- After the agent exits, `chitty run` commits whatever is left, force-adding `.docs/` (gitignored, so a report never reaches `main`), and removes the worktree but keeps the branch.
- The read fails if its branch changes anything under `chitty/`.
- `chitty run` moves the ticket to `planning` on `main`. The planner polls for that.

## Notes

Decided with the person, 2026-11-23: drop `TASK-272` and its dependents `TASK-271`, `TASK-273` and `TASK-274` once the `dropped` status (`TASK-599`) lands. Cold reads run as planner subagents instead, and this design is stale.

## History

- 2026-11-11T13:21:08Z vivid-yellowhammer → backlog
- 2026-11-23T19:39:20Z witty-yellow-vole: changed notes
