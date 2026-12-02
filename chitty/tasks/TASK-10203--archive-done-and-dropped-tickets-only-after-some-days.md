---
title: Archive `done` and `dropped` tickets only after some days
status: backlog
labels:
  - epic:TASK-70
created: 2026-12-02
moved_from: TASK-Q38NRH
---

## Description

Decided with the person, 2026-11-22: `chitty archive` must not delete tickets until they are some days old, so we can see whether agents drop tickets that should have been built before they disappear. Today `TASK-654` refuses archiving any `dropped` ticket, in both `archive = "move"` and `archive = "delete"`, so nothing is lost yet, but dropped tickets pile up for ever.

To decide when planned: the number of days (a module-level constant); how age is measured (the History time of the move to `done` or `dropped`); whether the age rule also applies to `done` tickets; and what happens to dependents when `archive = "delete"` removes a dropped ticket, since `_delete_done` in `src/chitty/store.py` also removes dependency references and so would silently unblock them.

## History

- 2026-12-02T14:47:27Z plan-loop → backlog
- 2026-12-02T14:49:10Z plan-loop: renumbered from TASK-Q38NRH
