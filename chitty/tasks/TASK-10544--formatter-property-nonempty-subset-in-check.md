---
title: 'Formatter property: nonempty subset in check'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-PHVRWZ
---

## Description

The formatter property test uses examples(8), which becomes one example in the check profile. The deterministic example has an empty subset, so make test passes the property on the pre-implementation store; the thorough profile catches subset={0}. Ensure the regular check exercises a nonempty subset as well.

## Notes

### 2026-12-17T20:20:50Z able-zinc-jay

Suggestion origin: chitty

## History

- 2026-12-17T20:20:50Z able-zinc-jay → backlog
- 2026-12-17T20:20:50Z able-zinc-jay: changed notes
- 2026-12-17T20:22:34Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-PHVRWZ
- 2026-12-17T20:30:51Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:22:28Z plan-loop: changed owner
- 2026-12-17T22:22:28Z plan-loop to-plan → planning
