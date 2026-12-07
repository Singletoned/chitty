---
title: Define label conventions for review kind and difficulty
status: dropped
labels:
  - needs-discussion
  - epic:TASK-308
  - owner:plan-loop
created: 2026-11-01
---

## Description

Tasks need tags such as `@design-review` and `@code-review` (which kind of review a ticket needs) and `@hard` and `@easy` (which model level should take it). Chitty already has a `labels` field (`--add-label`, `--rm-label`), so this is probably conventions plus display and filtering, not a new field: decide whether `@` is part of the stored label or only how labels are shown, which labels are suggested by the guide, and how `chitty list` and `chitty next` filter on them (TASK-76).

## Notes

Planner, 2026-11-12: the `@hard`/`@easy` part is now TASK-308 (a `difficulty` field mapped to agents in config). This ticket keeps the review-kind labels.

Backlog triage, 2026-11-30: the difficulty half is overtaken by the `difficulty` field (`TASK-311`, done). What is left is labels for the kind of review.

## Summary

I recommend dropping this ticket. The difficulty half is already built as the `difficulty` field (`TASK-311`). What is left is review-kind labels such as `design-review` and `code-review`, and the pipeline already covers both. The ticket never gave a case that the current statuses get wrong.

## History

- 2026-11-01 → backlog
- 2026-11-11T10:17:05Z vivid-yellowhammer: changed labels
- 2026-11-12T21:44:09Z kind-yellow-vole: changed notes
- 2026-11-30T20:31:09Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:48Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:38:19Z sunny-bronze-yellowhammer: replaced notes
- 2026-12-01T16:40:19Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T20:10:41Z plan-loop: changed owner
- 2026-12-01T20:10:41Z plan-loop to-plan → planning
- 2026-12-01T21:53:06Z human: changed summary
- 2026-12-01T21:53:06Z human planning → dropped
