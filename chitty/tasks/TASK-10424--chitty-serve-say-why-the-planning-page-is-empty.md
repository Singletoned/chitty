---
title: '`chitty serve`: say why the planning page is empty'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-V9MJ7Q
---

## Description

With no records in `<git common dir>/chitty/plan/`, `chitty serve` shows only a "Planning" heading. The person thought it was broken; the real cause was records still in the old `var/plan-loop/` folder. The empty page should say no tickets are waiting, name the folder it reads, and mention `var/plan-loop/` if records are still there.

## Notes

### 2026-12-07T21:40:25Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:25Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-V9MJ7Q
- 2026-12-07T22:21:14Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:44:44Z plan-loop: changed owner
- 2026-12-07T23:44:44Z plan-loop to-plan → planning
