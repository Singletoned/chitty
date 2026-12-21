---
title: 'plan loop: cold-read fails when cold_read_command unset'
status: dropped
created: 2026-12-21
provisional: true
---

## Description

In sump, the plan-loop prompt and planning guide tell the planner to run `chitty cold-read <ID>`, but it exits with 'cold_read_command is not configured'. The planner had to start a subagent by hand instead. Either `chitty guide setup`/`chitty run` should refuse to start plan loops without it, or the guide should give the fallback.

## Notes

### 2026-12-21T20:41:48Z quick-zinc-ibis

Suggestion origin: sump

## Summary

Already fixed by TASK-10536 (plan loop refuses when `cold_read_command` is unset).

## History

- 2026-12-21T20:41:47Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:48Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:51Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:51Z quick-zinc-ibis backlog → dropped
