---
title: Make runner failures and stalls impossible to miss (parent)
status: backlog
labels:
  - parent
created: 2026-11-30
moved_from: TASK-XTKK37
---

## Description

Parent, grouped in backlog triage 2026-11-30. Runner failures and stalled sessions are found late, by a person looking at terminals or ticket histories. `TASK-10061` sends every runner failure through the configured `error_reporter`, giving one queue; loud loop stops, stall detection, recorded models and a human attention view build on it.

Decided by the person, 2026-11-30: Chitty never depends on a particular error tracker. Sump is this repository's choice, configured, not built in; other projects may use Sentry or anything else.

## History

- 2026-11-30T20:28:57Z sunny-bronze-yellowhammer → backlog
- 2026-11-30T20:36:01Z sunny-bronze-yellowhammer: renumbered from TASK-XTKK37
- 2026-11-30T21:38:07Z sunny-bronze-yellowhammer: changed description
