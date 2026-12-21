---
title: Repair blocks a ticket whose cause was fixed outside the repo
status: planning
priority: medium
created: 2026-12-21
moved_from: TASK-V7R5Z2
---

## Description

In plinth on 2026-12-21, TASK-13 went to `error` because its reviewer refused production checks for lack of authorization. The owner then fixed the cause outside the repo, in their global agent instructions. `chitty run --errors` started a repair agent, which ran every check successfully and returned the ticket to `review`; the runner then logged "repair agent returned TASK-13 to review with no change beyond its ticket files" and moved it `review → blocked`. The owner saw `error → blocked` and assumed it had failed again; a planner had to read the log and move it back.

Suggested: when a repair agent returns a ticket to `review` with only ticket-file changes, keep it in `review` if the repair's note records evidence that the original cause is gone, or print the reason on the console line (for example `TASK-13: error → blocked (repair changed only ticket files)`) and say how to override.

## Notes

### 2026-12-21T20:41:47Z quick-zinc-ibis

Suggestion origin: plinth

## History

- 2026-12-21T20:41:47Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:47Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:43Z quick-zinc-ibis: changed priority
- 2026-12-21T20:47:43Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-V7R5Z2
- 2026-12-21T22:38:06Z plan-loop to-plan → planning
