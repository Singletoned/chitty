---
title: Hint `chitty edit --status` for an unknown `status` command
status: planning
owner: plan-loop
created: 2026-12-02
---

## Description

An agent ran `chitty status TASK-70 to-plan` and got 'No such command status'. COMMAND_HINTS in cli.py already maps update to edit; add status -> edit --status so the error says what to run. Cost: one wasted call per ticket in a loop (8 here).

## Notes

### 2026-12-02T15:48:38Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:38Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:38Z kind-ebony-gannet: changed notes
- 2026-12-03T19:43:14Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:22:28Z plan-loop: changed owner
- 2026-12-03T20:22:28Z plan-loop to-plan → planning
