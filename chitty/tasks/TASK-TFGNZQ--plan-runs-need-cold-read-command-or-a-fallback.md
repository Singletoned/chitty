---
title: Plan runs need cold_read_command or a fallback
status: dropped
created: 2026-12-17
provisional: true
---

## Description

In sump, chitty run --mode plan started a planner whose guide says to run chitty cold-read, but sump's chitty.toml sets plan_commands and not cold_read_command, so chitty cold-read failed with 'cold_read_command is not configured'. The planner fell back to an ad-hoc subagent. Suggest: chitty check (or run --mode plan) warns when plan_commands is set without cold_read_command, or chitty guide setup adds both together. Also the plan prompt says scratch files go in the ignored tmp/, but sump's .gitignore does not ignore tmp/; plan runs could check or create that ignore.

## Notes

### 2026-12-17T20:20:58Z able-zinc-jay

Suggestion origin: sump

## Summary

Duplicate of TASK-10536 (cold_read_command missing in plan runs); its tmp/ point is covered by TASK-10535.

## History

- 2026-12-17T20:20:58Z able-zinc-jay → backlog
- 2026-12-17T20:20:58Z able-zinc-jay: changed notes
- 2026-12-17T20:22:16Z able-zinc-jay: changed summary
- 2026-12-17T20:22:16Z able-zinc-jay backlog → dropped
