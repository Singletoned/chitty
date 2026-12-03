---
title: "No-commit worker runs: skip the full check, and reset easily"
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

In circuitry on 2026-11-29, `CIRCUIT-D3RBEC`, `CIRCUIT-EBK6T3` and `CIRCUIT-GJ6M3Y` each spent an hour in a hung check before going to `error`. Their workers had committed nothing beyond Chitty's own status edits.

1. When the ticket branch has no commits other than Chitty edits, the runner should skip the check and report that the worker made no changes, with its exit status.
2. A repair agent does not fit a ticket where nothing was done. Give a clear way to send it back to `todo` and remove its empty branch and worktree.

First confirm what remains on `main`: commit `812bf68d7` (TASK-445) restores the status of a stalled worker's ticket, and `run.py` now keeps an agent log. Neither has been shown to cover these two points.

## Notes

### 2026-12-02T15:48:18Z kind-ebony-gannet

Suggestion origin: circuitry

### 2026-12-03T19:42:32Z kind-ebony-gannet

Reopened (the person, 2026-12-03) with only the two unproven points; the missing agent log is fixed.

## History

- 2026-12-02T15:48:17Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:18Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:35Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:35Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:32Z kind-ebony-gannet: changed title, labels, description, notes, summary
- 2026-12-03T19:42:32Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T19:58:45Z plan-loop: changed owner
- 2026-12-03T19:58:45Z plan-loop to-plan → planning
