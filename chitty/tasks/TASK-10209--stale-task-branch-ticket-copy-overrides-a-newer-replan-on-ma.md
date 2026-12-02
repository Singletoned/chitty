---
title: Stale task-branch ticket copy overrides a newer replan on main
status: dropped
labels:
  - bug
  - epic:TASK-376
created: 2026-12-02
---

## Description

Seen in echonomicon TASK-H8WQDD (2026-11-30).

Sequence: a worker on branch `task-h8wqdd` moved the ticket doing -> to-plan (2026-11-27 23:06) with "Decision needed" notes. A planner then replanned it on `main` (2026-11-28 20:46, commit `fb54caa5`): resolved the decision in the description and set `todo`. But `chitty list`/`show` still read the branch copy (status `to-plan`, stale notes), because Chitty treats the task branch as holding the "latest committed version". The branch copy history even lists the worker's older 11-27 entries after the planner's 11-28 ones. `chitty edit` from main refused with "latest committed version is on branch task-h8wqdd".

Cost: the ticket sat in `to-plan` for ~2 days although it was ready, and the next planner had to diff main vs branch to see the decision had already been made.

Suggested fix: pick the latest version by history timestamp (or the newest status-change entry) rather than by branch presence; or when a planner edits a ticket on main that has a task branch, warn and/or write through to the branch.

## Notes

### 2026-12-02T15:48:14Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Folded into TASK-376 as an edge case (see the note there).

## History

- 2026-12-02T15:48:14Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:14Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:18Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:57Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:24Z kind-ebony-gannet: changed summary
- 2026-12-02T18:10:24Z kind-ebony-gannet backlog → dropped
