---
title: 'Plan loop: warn when cold_read_command is unset'
status: planning
labels:
  - epic:plan-loop
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-DJSBDR
---

## Description

In project sump, chitty.toml sets [plan_commands] for 'chitty run --mode plan' and the planning guide requires 'chitty cold-read', but cold_read_command is unset, so 'chitty cold-read TASK-42' failed with 'cold_read_command is not configured' and the planner had to run a cold read by hand through a subagent. Suggest: 'chitty check' (or 'chitty run --mode plan' at start) warns when plan_commands is set but cold_read_command is not, or cold-read falls back to agent_command.

## Notes

### 2026-12-17T20:20:53Z able-zinc-jay

Suggestion origin: sump

### 2026-12-17T20:22:18Z able-zinc-jay

Also reported as TASK-TFGNZQ (dropped as duplicate). Related: TASK-10511 documents cold_read_command in init and the setup guide, and excludes a general check warning; this one would warn only when plan_commands is set.

## History

- 2026-12-17T20:20:52Z able-zinc-jay → backlog
- 2026-12-17T20:20:53Z able-zinc-jay: changed notes
- 2026-12-17T20:22:18Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DJSBDR
- 2026-12-17T20:30:31Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:08:01Z plan-loop: changed owner
- 2026-12-17T22:08:01Z plan-loop to-plan → planning
