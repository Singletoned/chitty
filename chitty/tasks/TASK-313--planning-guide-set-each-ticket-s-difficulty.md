---
title: "Planning guide: set each ticket's `difficulty`"
status: dropped
labels:
  - epic:TASK-308
  - untestable
depends_on:
  - TASK-311
  - TASK-312
created: 2026-11-12
---

## Description

Part of `TASK-308`. Tickets now have a `difficulty` field (`TASK-311`) and `chitty run` picks each session's agent from it (`TASK-312`), but `chitty guide plan` does not tell planners to set it or what the levels mean.

Change `src/chitty/roles/plan.md`: add one bullet after the "Write the ticket you would want to receive" bullet and its sub-bullets, close to this:

> - Set `--difficulty` only when a ticket needs more than `low`, the usual level: unset means `low`, and work on `low` forces a good spec. Use `medium` when a clear spec still leaves judgement calls, and `high` when judgement is most of the work, such as rewriting docs or design text, or changes across many modules. Review runs one level higher.

Rules for the wording:

- Describe levels by the work, not by model names: models change, and the guide reaches every repository that uses Chitty.
- The guide grows by about four lines and cuts nothing: the level now decides which agent works and reviews every ticket, so planners need it in every session.

Out of scope: other guides, `docs/plan/`, `chitty run` behaviour (`TASK-312`).

## Notes

### 2026-12-03T19:33:51Z human

Sent back to backlog from planning. Planner's summary:

Adds one bullet to the planning guide (`src/chitty/roles/plan.md`) telling planners when to set a ticket's `difficulty`.
Unset means `low`, the usual level; `medium` is for a clear spec that still leaves judgement calls; `high` is for work that is mostly judgement, such as rewriting docs or design text, or changes across many modules.
The wording names no models, because models change and the guide reaches every repository.
The ticket gives the draft text, so the worker only has to place it.

## Summary

Backlog triage 2026-12-11, agreed with the person: `TASK-312` is dropped, so the guide advice is not needed.

## History

- 2026-11-12T21:44:07Z kind-yellow-vole → backlog
- 2026-11-12T22:13:17Z kind-yellow-vole: changed description
- 2026-12-01T16:40:53Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:09:15Z plan-loop: changed owner
- 2026-12-01T23:09:15Z plan-loop to-plan → planning
- 2026-12-01T23:09:48Z plan-loop: changed title, labels, owner, dependencies, description
- 2026-12-01T23:09:48Z plan-loop planning → to-approve
- 2026-12-03T19:33:51Z human: changed owner, notes
- 2026-12-03T19:33:51Z human to-approve → backlog
- 2026-12-12T00:09:05Z witty-amber-marten: changed summary
- 2026-12-12T00:09:05Z witty-amber-marten backlog → dropped
