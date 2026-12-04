---
title: "`chitty cold-read`: move the ticket status itself"
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-03
moved_from: TASK-B4QQ26
---

## Description

Found in the `TASK-10260` review (2026-12-03). Needs planning.

The planning guide has the planner set `-s cold-read`, run the reader, then set `-s planning`. `cold_read` in `src/chitty/run.py` only starts the reader; it changes no status. `chitty cold-read` could make both moves.

To settle: what to do when the reader exits non-zero, and how this fits `TASK-10214` (the warning that counts moves to `cold-read`). Shorten `src/chitty/roles/plan.md` to match. Drop this if the two edits are not worth automating.

## History

- 2026-12-03T20:26:21Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-B4QQ26
- 2026-12-04T09:12:40Z plan-loop: changed owner
- 2026-12-04T09:12:40Z plan-loop to-plan → planning
