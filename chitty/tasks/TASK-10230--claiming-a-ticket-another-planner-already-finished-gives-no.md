---
title: Claiming a ticket another planner already finished gives no warning
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

On 2026-11-28 a planner triaging the inbox ran `chitty edit TASK-10125 -s planning` in the main checkout to claim it. Another planner session (`witty-white-ibis`) had already planned it and moved it to `todo` 23 minutes earlier. The claim succeeded silently, and the first planner rewrote the finished ticket on a `plan/` branch; it was caught only because a cold reader saw four criteria where two were expected, then restored from Git. `chitty guide plan` says "Leave other planners' tickets alone", but nothing enforces it. Prevention: `-s planning` from `todo` (or from any status past `planning`) whose last planning transition was by another actor prints a warning naming that actor and when; or refuse unless `--force`.

## Notes

### 2026-12-02T15:48:25Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:24Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:25Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:31Z kind-ebony-gannet: changed labels
- 2026-12-02T17:14:04Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:06:20Z plan-loop: changed owner
- 2026-12-02T20:06:20Z plan-loop to-plan → planning
