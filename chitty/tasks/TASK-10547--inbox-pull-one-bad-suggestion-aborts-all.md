---
title: 'Inbox pull: one bad suggestion aborts all'
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-RK9H8C
---

## Description

On 2026-12-16, `chitty inbox --pull` in a plan worktree imported none of 23 suggestions because one (from spend-model, quoting an error message that itself contained backticks) failed the write check: "Description has broken backticks: code span starts inside a word". The planner had to list IDs, pull the other 22 with repeated `--id`, then add the bad one by hand and `--dismiss` it.

Fix: (1) validate suggestion text at `chitty suggest` time with the same checks `add` uses, so bad text is refused while the sender can fix it; (2) on `--pull`, import the valid suggestions and report each one that fails, naming its inbox ID, instead of aborting the whole pull.

## Notes

### 2026-12-17T20:20:56Z able-zinc-jay

Suggestion origin: chitty

## History

- 2026-12-17T20:20:56Z able-zinc-jay → backlog
- 2026-12-17T20:20:56Z able-zinc-jay: changed notes
- 2026-12-17T20:22:23Z able-zinc-jay: changed labels
- 2026-12-17T20:22:29Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-RK9H8C
- 2026-12-17T20:30:02Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:38:59Z plan-loop: changed owner
- 2026-12-17T21:38:59Z plan-loop to-plan → planning
