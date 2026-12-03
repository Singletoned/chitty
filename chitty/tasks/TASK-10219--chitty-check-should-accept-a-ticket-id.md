---
title: "`chitty check` should accept a ticket ID"
status: planning
owner: plan-loop
created: 2026-12-02
---

## Description

While planning TASK-592, `chitty check TASK-592` treated the ID as a path and failed with "TASK-592: not a task file in any chitty context". Every other command takes IDs, so a planner tried this first. It cost one wasted call; the warnings only showed up later, on a status change. Suggest resolving an argument that looks like an ID before treating it as a path.

## Notes

### 2026-12-02T15:48:19Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:19Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:19Z kind-ebony-gannet: changed notes
- 2026-12-03T19:42:56Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:15:17Z plan-loop: changed owner
- 2026-12-03T20:15:17Z plan-loop to-plan → planning
