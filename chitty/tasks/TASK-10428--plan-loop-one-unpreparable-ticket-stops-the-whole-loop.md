---
title: 'Plan loop: one unpreparable ticket stops the whole loop'
status: dropped
created: 2026-12-07
moved_from: TASK-Y6Z39R
---

## Description

In `run_plan` (`src/chitty/planning.py`), a failing `chitty worktree task` (rebase conflict on TASK-10185) raises `CalledProcessError` and `chitty run --loop --mode plan` stops. The next pass would pick the same ticket and stop again, so one bad branch blocks all planning until a person fixes it. The loop should send that ticket to `blocked` (or mark it for the person) with the error, and move on.

## Notes

### 2026-12-07T21:40:24Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Fixed by TASK-10369: the plan loop blocks a ticket whose worktree cannot be prepared and moves on.

## History

- 2026-12-07T21:40:24Z kind-ochre-toad → backlog
- 2026-12-07T21:40:24Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-Y6Z39R
- 2026-12-07T22:17:13Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:13Z kind-ochre-toad backlog → dropped
