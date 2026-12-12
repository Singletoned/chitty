---
title: 'Cold reads here: decide `cold_read_command`'
status: dropped
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-FPQA9H
---

## Description

For the person. Found in the `TASK-10260` review (2026-12-03).

`chitty.toml` here sets no `cold_read_command`, so planners start readers by hand from a long Pi command in `AGENTS.md`. That note is a trial due for recheck by 2026-11-30, now past. The plan loop uses the Haiku `cold-reader` agent.

- A (preferred): set `cold_read_command` on `main` to the Pi command and delete the trial note. `chitty cold-read` supplies the guide; the timeout must be part of the command.
- B: keep the Haiku agent as the only way and delete the trial note.

## Summary

Backlog triage 2026-12-11, agreed with the person: `chitty.toml` already sets `cold_read_command` (option A).

## History

- 2026-12-03T20:26:28Z plan-loop → backlog
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-FPQA9H
- 2026-12-12T00:09:02Z witty-amber-marten: changed summary
- 2026-12-12T00:09:02Z witty-amber-marten backlog → dropped
