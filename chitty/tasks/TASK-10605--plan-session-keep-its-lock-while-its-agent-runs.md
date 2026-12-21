---
title: 'Plan session: keep its lock while its agent runs'
status: backlog
labels:
  - bug
depends_on:
  - TASK-10606
created: 2026-12-21
moved_from: TASK-ZQ8K4N
---

## Description

If `chitty run --mode plan` is killed, its planning agent keeps running, but the lock that `hold_session_lock` in `src/chitty/planning.py` takes is released. The next planning run can then resume the same session in the same worktree while the first agent is still working there.

Work and review sessions get two fixes that may suit planning too: the agent inherits the lock, and a signal stops the agent's whole process tree. Found while planning `TASK-10594`, by reading the code; not seen in practice.

## History

- 2026-12-21T21:26:17Z plan-loop → backlog
- 2026-12-21T21:42:51Z plan-loop: renumbered from TASK-ZQ8K4N
- 2026-12-21T23:05:25Z plan-loop: changed dependencies
