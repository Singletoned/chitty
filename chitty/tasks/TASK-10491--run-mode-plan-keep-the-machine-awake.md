---
title: '`run --mode plan`: keep the machine awake'
status: backlog
labels:
  - epic:TASK-10153
priority: medium
depends_on:
  - TASK-10484
created: 2026-12-12
moved_from: TASK-T6ZWVP
---

## Description

Use `keep_awake()` from TASK-10484 around each planning agent session started by `run_plan` (`src/chitty/planning.py`), so a Mac does not sleep mid-session. Plan only after TASK-10484 lands, since it fixes the helper.

## History

- 2026-12-12T11:57:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:59:07Z plucky-zinc-wren: renumbered from TASK-T6ZWVP
