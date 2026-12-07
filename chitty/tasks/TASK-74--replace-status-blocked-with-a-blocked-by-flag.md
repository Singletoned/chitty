---
title: Replace status `blocked` with a `blocked_by` flag
status: dropped
labels:
  - epic:TASK-70
  - owner:plan-loop
depends_on:
  - TASK-82
  - TASK-73
created: 2026-11-01
---

## Description

`blocked` is a status, so a blocked task loses its place in the flow, stops counting as in progress, and keeps its reason in a note that outlives the block (circuitry `CIRCUIT-84`). Make it a flag instead, like a Kanban blocker sticker: an optional single-line frontmatter field `blocked_by` that says what the blockage is. A long explanation goes in a note, and `blocked_by` cites it (dated notes, TASK-73). The status stays where the work actually is.

With `blocked` and `queued` (TASK-70) as flags, the statuses become a straight line in the direction of travel: `backlog`, `todo`, `doing`, `review`, `done`. Agents pull from the right.

TASK-64's escalation currently sets status `blocked`; it should set `blocked_by` instead.

## Acceptance Criteria

- [ ] `blocked_by` is an optional single-line frontmatter field; `edit --blocked-by TEXT` sets it, `--blocked-by ""` clears it, and `list` and `show` display it beside the status
- [ ] Status `blocked` is removed. `chitty check` reports it, and `chitty fix` moves such a task back to its status before `blocked` (from History) with `blocked_by: "see notes"`
- [ ] Setting and clearing `blocked_by` are recorded in History
- [ ] TASK-64's escalation sets `blocked_by` (citing the escalation note) instead of status `blocked`, and the failed-review count restarts when `blocked_by` is cleared
- [ ] MCP sets, clears and reports `blocked_by` through the shared store code
- [ ] `PLAN.md`, `README.md` and the managed guide describe the flag and the five statuses; `version` is bumped

## Notes

Archived in backlog triage (human approved, 2026-11-11): folded into the open questions of TASK-255.

Restored from the archive (human, 2026-11-11): kept as its own ticket after TASK-255 was split.

## Summary

I recommend dropping this ticket, because its main idea no longer matches the code. It aimed for a straight line of five statuses with `queued` and `blocked` as flags, but there are now 12 statuses and TASK-70 shipped as a `🔗 waits on` marker, not a flag.

`blocked` is now the human hand-off state that the runner, both escalations and the work, review and repair guides rely on, so removing it would be a multi-ticket redesign. If you still want the flag, the smallest useful version keeps status `blocked` and adds a one-line `blocked_by` reason shown in `list` and `show`. Tell me and I will plan that instead.

## History

- 2026-11-01 → backlog
- 2026-11-11T10:18:45Z vivid-yellowhammer: changed notes
- 2026-11-11T10:36:45Z vivid-yellowhammer: changed notes
- 2026-11-30T20:30:58Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:47Z sunny-bronze-yellowhammer: changed dependencies
- 2026-12-01T16:40:17Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T20:09:43Z plan-loop: changed owner
- 2026-12-01T20:09:43Z plan-loop to-plan → planning
- 2026-12-01T21:53:55Z human: changed summary
- 2026-12-01T21:53:55Z human planning → dropped
