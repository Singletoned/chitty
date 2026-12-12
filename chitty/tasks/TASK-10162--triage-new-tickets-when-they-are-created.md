---
title: Triage new tickets when they are created
status: dropped
labels:
  - epic:plan-loop
created: 2026-11-30
moved_from: TASK-SSK284
---

## Description

The backlog grew to 140 tickets before a one-off triage (2026-11-30) dropped stale ones and grouped the rest (`docs/plan/backlog-order.toml`). The person's view: triage belongs at ticket creation, not in the planning loop. Consider a check when a ticket is added or pulled from the inbox (`chitty add`, `chitty inbox --pull`): flag likely duplicates, work already landed, and the epic it belongs to. Related: `TASK-636` (show possible duplicates).

## Notes

### 2026-12-03T19:31:44Z human

Sent back to backlog from planning. Planner's summary:

The ticket asks for new tickets to be triaged when they are created (`chitty add`, `chitty inbox --pull`), not in the planning loop. Triage would flag likely duplicates, work that has already landed, and the epic the ticket belongs to.

Nothing like this exists in the code yet. TASK-636 (show similar-title hints in `chitty inbox`) is the nearest work, and it was sent back to the backlog this morning. The approach depends on why, so I stopped before writing criteria.

## Summary

Backlog triage 2026-12-11, agreed with the person: duplicate hints shipped as `TASK-636`; the rest is too vague to plan.

## History

- 2026-11-30T21:38:45Z vivid-khaki-otter → backlog
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-SSK284
- 2026-12-01T16:42:30Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:52:27Z plan-loop: changed owner
- 2026-12-03T10:52:27Z plan-loop to-plan → planning
- 2026-12-03T19:31:44Z human: changed owner, notes
- 2026-12-03T19:31:44Z human planning → backlog
- 2026-12-12T00:09:11Z witty-amber-marten: changed summary
- 2026-12-12T00:09:11Z witty-amber-marten backlog → dropped
