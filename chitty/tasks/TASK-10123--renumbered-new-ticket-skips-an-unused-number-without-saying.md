---
title: Renumbered new ticket skips an unused number without saying why
status: planning
created: 2026-11-28
---

## Description

In sump the highest ticket was TASK-31 and `chitty list --all` showed no TASK-32. `chitty add` gave `TASK-R62C56`, and `chitty renumber` turned it into TASK-33. The agent had already written "TASK-32" into another ticket, predicting the next ID, and had to fix it. Prevention: let `chitty add` allocate the sequential ID directly on a `plan/` branch, or print why a number was skipped.

## Notes

Suggestion origin: sump

## History

- 2026-11-28T13:02:08Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T19:43:20Z mellow-pearl-adder backlog → planning
