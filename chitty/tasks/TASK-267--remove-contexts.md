---
title: Remove contexts
status: planning
labels:
  - epic:TASK-262
owner: plan-loop
depends_on:
  - TASK-266
created: 2026-11-11
---

## Description

- Split before planning. Replace `[contexts]` with one `prefix`; new tickets go in `chitty/tasks/`, including `BACKLOG-` ones; remove `-c`, `chitty move` and per-context `review` and `random_ids`; `chitty init` stops writing `human` and `backlog`.
- `old_prefixes` (number bankruptcy, `TASK-10053`, built per context) moves to the top level beside `prefix`, so restarting numbering under a new prefix still works without contexts.
- `chitty init` leaves existing `[contexts]` tables alone, and Chitty ignores them once contexts are removed. Cleaning them up is decided afterwards.

## History

- 2026-11-11T11:35:16Z vivid-yellowhammer → backlog
- 2026-11-11T11:39:08Z vivid-yellowhammer: changed description
- 2026-11-30T21:38:01Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T22:11:04Z sunny-bronze-yellowhammer: changed dependencies
- 2026-12-01T16:40:33Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:04:20Z plan-loop: changed owner
- 2026-12-01T22:04:20Z plan-loop to-plan → planning
