---
title: '`chitty add` in a ticket worktree lands on the branch'
status: planning
labels:
  - bug
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-ZZHF3X
---

## Description

Evidence (circuitry): while reviewing CIRCUIT-JJDSX5, the reviewer ran `chitty add`, creating CIRCUIT-NADZ65 "Fix scraper property-test deadline failures" (commit a6ca0b1). That commit exists only on branch `circuit-jjdsx5`. The review then blocked JJDSX5 on NADZ65, so the follow-up ticket can never reach `main` until the blocked ticket lands: a circular wait. On `main`, `chitty show CIRCUIT-NADZ65` says "no task", and the note's reference leads nowhere.

Proposed: `chitty add` (and `suggest`-style follow-ups) run from a ticket worktree should commit the new ticket to `main` (as with plan worktrees), or refuse and say to use `chitty worktree plan`.

## Notes

### 2026-12-12T11:17:53Z plucky-zinc-wren

Suggestion origin: circuitry

## History

- 2026-12-12T11:17:52Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:53Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:07Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:07Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZZHF3X
- 2026-12-12T11:26:40Z plan-loop: changed owner
- 2026-12-12T11:26:40Z plan-loop to-plan → planning
