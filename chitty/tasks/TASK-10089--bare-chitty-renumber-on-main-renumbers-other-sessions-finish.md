---
title: Bare `chitty renumber` on `main` renumbers other sessions' finished tickets
status: planning
created: 2026-11-28
---

## Description

2026-11-27 10:55, commit `1a0f760c4`: a planning session ran bare `chitty renumber` after planning `TASK-117` and `TASK-JZNQWS`. On `main` it renumbers every provisional ticket (kept by `TASK-10068`), so it also renumbered `TASK-FER4EB`, by then `done`, to `TASK-10082`. Its old ID in other sessions' notes, logs and conversations stops resolving. The person decided (2026-11-26) that numbers are given when a ticket first reaches `main`. Options: (a) on `main`, bare renumber selects only provisional tickets not yet committed on `main` (new in the working tree); (b) planners renumber by path, and the plan guide says so. (a) matches the off-`main` rule of `TASK-10068`.

## Notes

Suggestion origin: chitty

## History

- 2026-11-28T13:02:00Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:00Z mellow-pearl-adder: changed notes
- 2026-11-28T19:41:26Z mellow-pearl-adder backlog → planning
