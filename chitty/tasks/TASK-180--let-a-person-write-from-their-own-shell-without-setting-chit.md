---
title: Let a person write from their own shell without setting `CHITTY_ACTOR`
status: dropped
labels:
  - epic:TASK-283
  - owner:plan-loop
priority: low
created: 2026-11-05
---

## Description

`actor()` in `src/chitty/actor.py` raises `cannot determine actor` outside an agent session, so `chitty edit TASK-142 -s doing` failed when the human ran it on 2026-11-05. Decide what a person's actor should be before this is refined. A fallback must not credit an unsupported agent's writes to a person.

## Notes

Reproduced on 2026-11-13 in `echonomicon`: `uv run chitty run --loop --mode work -- --model gpt-6-luna` failed before starting the run with `cannot determine actor; set CHITTY_ACTOR or provide one of CLAUDE_CODE_SESSION_ID, CHITTY_PI_SESSION_ID, PI_SESSION_ID, CODEX_THREAD_ID, CODEX_SESSION_ID`. This is the same underlying human-shell case: `chitty run` resolves the actor while preparing its error context, before assigning its generated run actor.

Fixed the `chitty run` path on 2026-11-13: it now assigns its generated run actor before argument validation and queue selection, so an ordinary shell without agent identity can start a run. Regression coverage is in `tests/test_run_error_reporter.py`; direct human writes such as `chitty edit` still require the separate actor decision described by this ticket.

## Summary

A person's actor name already exists in practice: it is `human`. `CHITTY_ACTOR=human` works, and `chitty edit --human` records `human` with no agent variables set (I checked this in a scratch repository).
In a plain shell, though, every other write still fails with `cannot determine actor`. That includes `chitty add`, `chitty suggest`, `chitty archive` and a plain `chitty edit`.
So the open question is not what to call a person. It is how Chitty tells a person apart from an agent it does not recognise.
This matters because `human` has extra rights. It skips planning-claim checks (`claim_refusal` in `src/chitty/model.py`) and the planner check on moving a ticket back to `planning` (`src/chitty/store.py`). An agent wrongly credited as `human` would get those rights too.

## History

- 2026-11-05T09:37:44Z mellow-newt → backlog
- 2026-11-13T10:29:08Z lively-violet-puffin: changed notes
- 2026-11-13T10:32:41Z lively-violet-puffin: changed notes
- 2026-11-30T20:31:17Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:34Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-04T09:36:40Z plan-loop: changed owner
- 2026-12-04T09:36:40Z plan-loop to-plan → planning
- 2026-12-04T11:17:24Z human: changed summary
- 2026-12-04T11:17:24Z human planning → dropped
