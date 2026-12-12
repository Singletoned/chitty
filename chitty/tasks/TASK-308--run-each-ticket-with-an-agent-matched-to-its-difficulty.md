---
title: Run each ticket with an agent matched to its difficulty
status: dropped
created: 2026-11-12
---

## Description

- Parent. Asked for by the human: each ticket says how hard it is, `low`, `medium` or `high`, and config maps each level to an agent, because which models fit each level changes often.
- Today `owner` reserves `todo`/`doing` tickets for `chitty run --owner NAME`, but plain `chitty run` still takes owned `review` tickets, so a weak reviewer can review strong-model work. Seen 2026-11-12: tightening `docs/plan/` had to be done in the planning session.
- Children, smallest first: the ticket field, the config map used by `chitty run` for work and review, and planning-guide advice on choosing a level.
- Decided with the human, 2026-11-12: an unset difficulty is `low`. Work runs at the ticket's level and review one level higher (capped at `high`), so the usual ticket is worked on `low`, which forces good specs, and reviewed on `medium`. Planning runs on `high`.

## Notes

Suggestion origin: chitty

### 2026-12-02T22:49:47Z human

Sent back to backlog from planning. Planner's summary:

TASK-308 is a parent that only groups work. Its children, labelled `epic:TASK-308`, hold all of it, so there is nothing left here for a worker to do.

The field is done (TASK-311, plus TASK-10041 for MCP). The config map used by `chitty run` (TASK-312) and the planning-guide advice (TASK-313) are in `to-plan` and already state your decisions: an unset difficulty is `low`, and review runs one level up, capped at `high`.

I recommend dropping this ticket. If it went to `todo`, the runner would pick up a ticket with no criteria.

## Summary

Backlog triage 2026-12-11, agreed with the person: grouping ticket only; its children are done or dropped.

## History

- 2026-11-12T21:43:32Z kind-yellow-vole → backlog
- 2026-11-12T21:43:34Z kind-yellow-vole: changed notes
- 2026-11-12T21:44:01Z kind-yellow-vole: changed title, description
- 2026-11-12T22:13:07Z kind-yellow-vole: changed description
- 2026-12-01T16:40:48Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:01:27Z plan-loop: changed owner
- 2026-12-01T23:01:27Z plan-loop to-plan → planning
- 2026-12-02T22:49:47Z human: changed owner, notes
- 2026-12-02T22:49:47Z human planning → backlog
- 2026-12-12T00:09:03Z witty-amber-marten: changed summary
- 2026-12-12T00:09:03Z witty-amber-marten backlog → dropped
