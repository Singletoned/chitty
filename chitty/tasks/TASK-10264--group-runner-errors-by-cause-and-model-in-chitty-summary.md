---
title: Group runner errors by cause and model in `chitty summary`
status: backlog
labels:
  - epic:TASK-10153
depends_on:
  - TASK-657
created: 2026-12-03
moved_from: TASK-WDWDD8
---

## Description

Spotting a jump in agent stalls (as in TASK-657's evidence, 2026-11-20) took a manual search of agent session files. Let `chitty summary` (or `chitty list -s error`) group runner errors by cause (the `Runner error (<phase>):` first line, without the ticket ID) and by model (the `Model:` line TASK-657 adds), so a change like a new model raising stalls shows without digging. Needs a design for how causes are normalised into groups.

## History

- 2026-12-03T07:48:53Z plan-loop → backlog
- 2026-12-03T07:52:14Z plan-loop: renumbered from TASK-WDWDD8
