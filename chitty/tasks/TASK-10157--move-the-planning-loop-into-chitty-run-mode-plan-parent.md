---
title: Move the planning loop into `chitty run --mode plan` (parent)
status: done
labels:
  - epic:plan-loop
  - parent
  - close-as-done
created: 2026-11-30
moved_from: TASK-F4W8G2
---

## Description

The planning loop began as `scripts/plan_loop.py` so it could change cheaply while we learned. The person judged the trial a success (2026-12-04), so it now moves into Chitty:

- `chitty run --mode plan` (and `--loop`) plans `to-plan` tickets. It is not part of the default loop, as with `--errors`.
- The agent is configurable through `[plan_commands]` (`start`, `resume`, `join`); this repository uses Claude Opus.
- `chitty join <ID>` joins a planning session; `chitty serve` serves the review page.
- The page acts in place without reloading, lets the person send a plan back with a note, and shows each plan's problem and plan separately.

Records live in `<git common dir>/chitty/plan/`. Code lives in `src/chitty/planning.py`, with `cli.py` thin. Planners and `chitty next` skip tickets owned by `plan-loop`.

Children: the `epic:plan-loop` tickets, ending with the person's trial ticket.

## Notes

### 2026-12-12T00:20:29Z witty-amber-marten

Backlog triage 2026-12-11: agreed with the person to close as `done` (work shipped, no open children), but a planner cannot close it (review needs a different session). Labelled `close-as-done` until Chitty offers a direct close; see the inbox suggestion about closing grouping tickets.

## Summary

All child tickets done; the work shipped.

## History

- 2026-11-30T21:38:44Z vivid-khaki-otter → backlog
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-F4W8G2
- 2026-12-05T08:49:30Z witty-silver-jay: changed description
- 2026-12-05T08:52:56Z witty-silver-jay: changed description
- 2026-12-12T00:09:00Z witty-amber-marten: changed owner
- 2026-12-12T00:09:00Z witty-amber-marten backlog → review
- 2026-12-12T00:20:29Z witty-amber-marten: changed labels, notes
- 2026-12-12T00:20:29Z witty-amber-marten review → backlog
- 2026-12-12T11:55:03Z human: changed summary
- 2026-12-12T11:55:03Z human backlog → done
