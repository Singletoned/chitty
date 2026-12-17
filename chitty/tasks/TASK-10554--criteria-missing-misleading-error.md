---
title: 'Criteria missing `[ ]`: misleading error'
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-ZWGJCR
---

## Description

Planning TASK-10517, `chitty edit --sections-file -` with `## Acceptance Criteria` items written as `1. New test ...` (no `[ ]` checkbox) failed with "`## Acceptance Criteria` may only contain one-line list items". The items were one-line list items; the missing checkbox was the real problem. Either accept numbered items without a checkbox (add `[ ]` automatically) or say that a checkbox is missing. Cost: one failed edit and a guess.

## Notes

### 2026-12-17T20:20:57Z able-zinc-jay

Suggestion origin: chitty

## History

- 2026-12-17T20:20:56Z able-zinc-jay → backlog
- 2026-12-17T20:20:57Z able-zinc-jay: changed notes
- 2026-12-17T20:22:24Z able-zinc-jay: changed labels
- 2026-12-17T20:22:27Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-ZWGJCR
- 2026-12-17T20:30:24Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:55:10Z plan-loop: changed owner
- 2026-12-17T21:55:10Z plan-loop to-plan → planning
