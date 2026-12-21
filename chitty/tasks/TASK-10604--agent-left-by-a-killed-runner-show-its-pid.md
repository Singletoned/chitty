---
title: 'Agent left by a killed runner: show its PID'
status: backlog
depends_on:
  - TASK-10603
created: 2026-12-21
moved_from: TASK-XRSJJ9
---

## Description

When a runner is killed, `TASK-10603` makes its agent keep the ticket locked. The refusal and `chitty show` then name the PID of the dead runner, not the agent. Nothing enforces `agent_timeout` on that agent, so a person who wants to stop it has to search the process list.

One option is to write the agent's PID to the lock record when a session starts and show it with the lock. Decide what the record says between sessions, and that the PID may be a wrapper such as `uv run`.

## History

- 2026-12-21T21:38:48Z plan-loop → backlog
- 2026-12-21T21:42:51Z plan-loop: renumbered from TASK-XRSJJ9
