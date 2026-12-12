---
title: '`chitty land` message: name planned tickets only'
status: planning
labels:
  - owner:plan-loop
priority: low
created: 2026-12-12
moved_from: TASK-T38SDC
---

## Description

In circuitry, a plan branch carried two new tickets plus a `chitty fix` commit that migrated legacy `owner: "@antigravity"` keys to labels in 65 task files. `chitty land` (0.14.0) wrote the subject 'chitty: plan CIRCUIT-1, CIRCUIT-113, ... HUMAN-6' with 67 IDs, burying the two tickets actually planned (CIRCUIT-155, CIRCUIT-156) and dropping the commit's own message 'chitty: migrate legacy owner keys to labels'. Suggest: name only tickets whose content changed beyond mechanical migrations, or cap the list (e.g. 'plan CIRCUIT-155, CIRCUIT-156 and 65 migrated'), and keep branch commit messages in the body. Also: since `chitty land` already knows the fix is safe, it could offer to run `chitty fix` itself rather than failing with 'legacy owner key: run chitty fix'.

## Notes

### 2026-12-12T11:18:00Z plucky-zinc-wren

Suggestion origin: circuitry

## History

- 2026-12-12T11:18:00Z plucky-zinc-wren → backlog
- 2026-12-12T11:18:00Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:20Z plucky-zinc-wren: changed title, priority
- 2026-12-12T11:20:20Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-T38SDC
- 2026-12-12T12:13:25Z plan-loop: changed owner
- 2026-12-12T12:13:25Z plan-loop to-plan → planning
