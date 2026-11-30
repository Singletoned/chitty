---
title: Move the planning loop into `chitty run --mode plan` (parent)
status: backlog
labels:
  - epic:plan-loop
  - parent
created: 2026-11-30
moved_from: TASK-F4W8G2
---

## Description

The long-term home of the planning loop, decided with the person on 2026-11-30. It starts as `scripts/plan_loop.py` (the other `epic:plan-loop` tickets) so it can change cheaply while we learn. Once it has planned real tickets, fold it into `chitty run`: `--mode plan` claims `to-plan` tickets, and the records, review page and resume command become Chitty features in `store.py`, with `cli.py` and `mcp.py` kept thin. Planners and `chitty next` skip tickets owned by `plan-loop`, as the script's prompt asks today.

Plan the children after the trial ticket for the script reports back.

## History

- 2026-11-30T21:38:44Z vivid-khaki-otter → backlog
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-F4W8G2
