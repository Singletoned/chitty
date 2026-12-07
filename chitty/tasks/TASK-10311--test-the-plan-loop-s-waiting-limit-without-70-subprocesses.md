---
title: Test the plan loop's waiting limit without 70 subprocesses
status: dropped
labels:
  - owner:plan-loop
created: 2026-12-03
---

## Description

`tests/test_plan_loop.py::test_waiting_limit` takes about 27 s, the slowest test in the 2026-12-03 audit. `WAITING_LIMIT = 25` makes it run about 70 `chitty` subprocesses to test a counter in `run()` in `scripts/plan_loop.py`.

Move the counting into a pure function and test that directly, covering what the test covers now: the status filter, answered versus `discuss` records, dropped tickets, and stopping at the limit. Other tests already cover resuming answered sessions before claiming (`test_answered_session_resumes_first`) and never resuming `discuss` (`test_discuss_is_never_resumed`).

## Summary

The ticket is already done. Commit `21cc41b5d` ("Extract pure planning loop choices", TASK-10276) deleted `tests/test_plan_loop.py::test_waiting_limit` and moved the counting into the pure function `waiting_count` in `scripts/plan_loop.py`. That function is covered by the Hypothesis property test `tests/test_plan_loop.py::test_waiting_count`. TASK-10286 ("Delete the last plan loop process tests", `done`) later removed every other test in that file that started a process. Nothing is left to plan, so I suggest dropping it.

## History

- 2026-12-03T22:59:37Z zesty-jade-newt → to-plan
- 2026-12-04T09:29:01Z plan-loop: changed owner
- 2026-12-04T09:29:01Z plan-loop to-plan → planning
- 2026-12-04T11:17:49Z human: changed summary
- 2026-12-04T11:17:49Z human planning → dropped
