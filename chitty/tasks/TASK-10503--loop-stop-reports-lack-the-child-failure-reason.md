---
title: Loop stop reports lack the child failure reason
status: backlog
labels:
  - epic:TASK-10153
created: 2026-12-12
moved_from: TASK-CV4DCE
---

## Description

On 2026-12-12 at 21:55 UTC, Sump reported `chitty run --loop stopped: exit 1` from actor `brisk-white-adder` (occurrence `b89e28be63ca4045b04bec8cdff89372`, release `ffde310d3`). The report had no diagnostic or reference to one. The latest ticket agent log contained a successful review, not the stop reason, so the cause of this exit is unconfirmed.

`src/chitty/run.py` runs each loop attempt with inherited output and reports the exit code, forwarded arguments, and loop actor. `TASK-502` deliberately reports loop stops separately from child failures; a child can exit before its own reporter runs. Plan how to make the stop report point to the failing attempt's diagnostic even in that case, without buffering live terminal output or sending unbounded or sensitive output to the reporter. Keep exit and idle behavior unchanged.

## History

- 2026-12-12T22:45:26Z calm-quartz-eel → backlog
- 2026-12-12T22:45:38Z calm-quartz-eel: renumbered from TASK-CV4DCE
