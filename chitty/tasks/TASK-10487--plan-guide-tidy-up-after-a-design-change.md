---
title: 'Plan guide: tidy up after a design change'
status: planning
labels:
  - untestable
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-ZXC64Y
---

## Description

When a design changes after its tickets reached `todo`, runners may already be working to the old design. The person decided (2026-12-12) that a wasted worker run is acceptable and that no mechanism should stop or cancel a claimed ticket, but that there must be a clear way to tidy up afterwards. Today `src/chitty/roles/plan.md` says nothing about it, so planners improvise.

What happened: "Map ticket prefixes" (TASK-10469) landed as `done` at 2026-12-11T23:35Z. The runner claimed TASK-10467 at 23:37Z. The design changed while a planner rewrote both in an unlanded plan branch. TASK-10467's worker returned it to `to-plan` at 23:48Z (only because the old design broke tests). TASK-10469's landed code had to be replaced by a new ticket (TASK-10473). The planner worked this out by hand, including a failed `git revert` of a plan-branch edit that a landing had overtaken.

Proposed text for `roles/plan.md`, next to the "Close a ticket" bullet. When a design changes, handle each affected ticket by its status on `main`:
- `todo`: move it to `planning` on `main` first, then rewrite it.
- `doing` or `review`: leave it alone; tidy up once the run ends.
- Returned to `to-plan`: rewrite it and clear the worker's notes with `--set-notes ''`.
- `done` with code the new design replaces: never reopen it; add a new ticket that replaces that code, naming the landed commit, and point dependents at the new ticket.

Guide text only; no new command or runner change.

## Notes

### 2026-12-12T11:17:59Z plucky-zinc-wren

Suggestion origin: chitty

## History

- 2026-12-12T11:17:58Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:59Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:18Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:18Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZXC64Y
- 2026-12-12T11:56:55Z plan-loop: changed owner
- 2026-12-12T11:56:55Z plan-loop to-plan → planning
