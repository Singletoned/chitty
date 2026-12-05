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

The planning loop began as `scripts/plan_loop.py` so it could change cheaply while we learned. The person judged the trial a success (2026-12-04), so it now moves into Chitty:

- `chitty run --mode plan` (and `--loop`) plans `to-plan` tickets. It is not part of the default loop, as with `--errors`.
- The agent is configurable through `[plan_commands]` (`start`, `resume`, `join`); this repository uses Claude Opus.
- `chitty join <ID>` joins a planning session; `chitty serve` serves the review page.
- The page acts in place without reloading, lets the person send a plan back with a note, and shows each plan's problem and plan separately.

Records live in `<git common dir>/chitty/plan/`. Code lives in `src/chitty/planning.py`, with `cli.py` thin. Planners and `chitty next` skip tickets owned by `plan-loop`.

Children: the `epic:plan-loop` tickets, ending with the person's trial ticket.

## History

- 2026-11-30T21:38:44Z vivid-khaki-otter → backlog
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-F4W8G2
- 2026-12-05T08:49:30Z witty-silver-jay: changed description
- 2026-12-05T08:52:56Z witty-silver-jay: changed description
