---
title: Test the plan loop's waiting limit without 70 subprocesses
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

`tests/test_plan_loop.py::test_waiting_limit` takes about 27 s, the slowest test in the 2026-12-03 audit. `WAITING_LIMIT = 25` makes it run about 70 `chitty` subprocesses to test a counter in `run()` in `scripts/plan_loop.py`.

Move the counting into a pure function and test that directly, covering what the test covers now: the status filter, answered versus `discuss` records, dropped tickets, and stopping at the limit. Other tests already cover resuming answered sessions before claiming (`test_answered_session_resumes_first`) and never resuming `discuss` (`test_discuss_is_never_resumed`).

## History

- 2026-12-03T22:59:37Z zesty-jade-newt → to-plan
- 2026-12-04T09:29:01Z plan-loop: changed owner
- 2026-12-04T09:29:01Z plan-loop to-plan → planning
