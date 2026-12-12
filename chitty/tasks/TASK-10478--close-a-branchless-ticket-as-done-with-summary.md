---
title: Close a branchless ticket as `done` with `--summary`
status: planning
labels:
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-FQCGB6
---

## Description

Seen 2026-12-11 in backlog triage, with the person's agreement to close 10 parent/grouping tickets (TASK-262, TASK-376, TASK-607, TASK-619, TASK-621, TASK-635, TASK-10149, TASK-10150, TASK-10154, TASK-10157) as `done`: every child was closed and the features had shipped.

Path tried: `-s done` refuses from `backlog` ("requires -s review first"); `-s review` ran the full check (about 2-3.5 min each, ~30 min total, see the earlier suggestion about the check on code-less tickets); `-s done` then needs a `Reviewed:` note; and with that note it refuses because the same session moved the ticket to review (self-review). So the tickets sit in `review` in the runner's queue, where each would cost a reviewer session to approve a ticket with no criteria and no branch.

`dropped --summary` works directly from any status. Suggest the same for `done` on tickets with no branch and no criteria (a `--summary` saying where the work landed), or a documented way for a planner to close a grouping ticket. Also: `edit -s done` from `backlog` could say up front that the session will not be able to finish the review itself, before spending minutes on the check.

## Notes

### 2026-12-12T11:17:58Z plucky-zinc-wren

Suggestion origin: chitty

### 2026-12-12T11:20:11Z plucky-zinc-wren

Triage: absorbs TASK-CCQFD8 (moving a code-less ticket to `review` runs the full check, about 2 minutes each). People already can (`HUMAN_DONE_SUMMARY_STATUSES` in `store.py`); agents cannot. Ten `#close-as-done` parent tickets in the backlog wait on this.

## History

- 2026-12-12T11:17:57Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:58Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:11Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:11Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-FQCGB6
- 2026-12-12T11:35:53Z plan-loop: changed owner
- 2026-12-12T11:35:53Z plan-loop to-plan → planning
