---
title: Edit and archive tickets in unconfigured directories under `chitty/`
status: planning
labels:
  - epic:TASK-262
owner: plan-loop
depends_on:
  - TASK-266
created: 2026-11-11
---

## Description

- After TASK-266, tickets in a directory under `chitty/` with no configured context can be read but not written: `review_required`, `next_number` and `_set_archived` in `src/chitty/store.py` index `config.contexts` by name and raise.
- Make `chitty edit` (including `-s done`) and `chitty archive` work on them, with the repository default `review`. No new tickets are ever added there.

## History

- 2026-11-11T13:42:18Z vivid-yellowhammer → backlog
- 2026-12-01T16:40:36Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:29:30Z plan-loop: changed owner
- 2026-12-01T22:29:30Z plan-loop to-plan → planning
