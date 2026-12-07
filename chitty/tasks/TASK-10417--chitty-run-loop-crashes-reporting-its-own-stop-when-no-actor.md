---
title: '`chitty run --loop` crashes reporting its own stop when no actor is set'
status: backlog
created: 2026-12-07
moved_from: TASK-RE3679
---

## Description

Running `chitty run --loop --mode plan` in a plain terminal: when the child run failed (`summary not replaced` for TASK-561), `run_loop` in `src/chitty/run.py` called `actor()` for the error report and raised `cannot determine actor; set CHITTY_ACTOR or provide one of CLAUDE_CODE_SESSION_ID, ...`. The report never reached `error_reporter`/sump, and the person saw a second, unrelated error. The plan child sets `CHITTY_ACTOR=plan-loop` only in its own environment. The loop's stop report should not need an actor from the environment (or the loop should set one for itself).

## Notes

### 2026-12-07T21:40:18Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:18Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-RE3679
