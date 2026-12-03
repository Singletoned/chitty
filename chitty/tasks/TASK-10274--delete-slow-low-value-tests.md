---
title: Delete slow, low-value tests
status: backlog
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10167
created: 2026-12-03
moved_from: TASK-XFWDGK
---

## Description

Decided with the person, 2026-12-01: delete tests that are slow and guard obscure corner cases, using the utility-against-time plot from `TASK-10167`. Choosing them waits for that plot. `TASK-593` picks tests to leave `make check` from the same plot, so plan both together.

## History

- 2026-12-03T12:35:14Z plan-loop → backlog
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-XFWDGK
