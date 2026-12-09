---
title: 'Plan loop: skip `to-plan` tickets with unfinished dependencies'
status: done
created: 2026-12-09
moved_from: TASK-VN79WF
---

## Description

The plan loop starts planning a `to-plan` ticket even when its dependencies are unfinished. `choose_ticket` in `src/chitty/planning.py` skips only tickets with an owner or a branch. The work runner already refuses `todo` tickets with unfinished dependencies (`_ticket_action` in `src/chitty/store.py`). For example, `TASK-593` was claimed while the three tickets it depends on were unfinished. Its central decision needed one of those tickets' output, so it went through five planning rounds and the person had to move it back to `backlog` by hand.

Change `src/chitty/planning.py`:

- In `run_plan`, after reading the `to-plan` tickets, open the main checkout with `Repo.open` and set `ticket["waits"]` on each ticket to `dependency_reason(repo, stored)` from `src/chitty/store.py`. That is `None` when every dependency is done, and otherwise a text such as `🔗 waits on TASK-2`. A broken dependency also gives a text, so the ticket is skipped and the reason shown.
- `choose_ticket` also skips tickets whose `waits` is set.
- `no_ticket_message` keeps one reason per ticket: its owner, else its branch, else its `waits` text.

Out of scope: a planning outcome for a ticket that finds a new dependency mid-session (`TASK-10433`), and changing `chitty list --json`.

Existing tests to update: `tests/test_planning.py::test_choose_ticket` and `tests/test_planning.py::test_no_ticket_message` generate tickets without `waits`; add it as an optional key, and extend the message property to the reason order above.

Regression tests: `tests/test_planning.py::test_run_plan_starts_and_resumes`, `tests/test_planning.py::test_run_plan_reports_skipped_owned_tickets`, `tests/test_planning.py::test_run_plan_skips_branch_ticket`.

## Acceptance Criteria

- [x] `tests/test_planning.py::test_choose_ticket` passes as a Hypothesis property over lists of tickets with optional `owner`, `branch` and `waits`: the result is the first ticket with none of the three set, or `None`.
- [x] `tests/test_planning.py::test_run_plan_skips_ticket_with_unfinished_dependencies` passes. `TASK-1` is `todo`, and `TASK-2` is `to-plan` and depends on `TASK-1`. `chitty run --mode plan` exits 3, starts no agent, and stderr names `TASK-2` and `waits on TASK-1`. After `TASK-1` is set to `done`, the next run starts the agent for `TASK-2`.

## Plan

Extend selection and skip messages with dependency reasons from the main checkout; add property and end-to-end tests, verify they fail before the fix, then run formatting and checks.

## Notes

### 2026-12-09T23:22:26Z able-indigo-urchin

Before the fix, both extended properties failed on waits-only tickets and the end-to-end test started the agent instead of exiting 3. The fixture sets the dependency to done directly, as existing runner tests do, because the CLI requires review before done.

### 2026-12-09T23:31:37Z upbeat-ochre-wren

Reviewed: Passed; make check and make test (1860 passed, 759 subtests) succeeded.
1: pass - test_choose_ticket passes; on the merge base with the changed tests, pytest failed on a waits-only ticket. test_no_ticket_message also failed on the base and passes now.
2: pass - test_run_plan_skips_ticket_with_unfinished_dependencies passes; on the merge base with the changed tests, pytest failed because the first run exited 0 instead of 3. The specified regression tests pass in make test.

## Summary

Planning skips tickets with unfinished or broken dependencies and reports the dependency reason after owner and branch. Extended selection and message properties and added an end-to-end dependency test; all failed before the fix. make check and make test pass.

## History

- 2026-12-09T22:49:19Z plan-loop → planning
- 2026-12-09T22:50:55Z plan-loop planning → cold-read
- 2026-12-09T22:51:20Z plan-loop: cold read
- 2026-12-09T22:51:24Z plan-loop cold-read → planning
- 2026-12-09T22:51:43Z plan-loop: changed description
- 2026-12-09T22:52:00Z plan-loop planning → to-approve
- 2026-12-09T22:52:07Z plan-loop: renumbered from TASK-VN79WF
- 2026-12-09T22:56:49Z human: changed owner
- 2026-12-09T22:56:49Z human to-approve → todo
- 2026-12-09T23:18:56Z able-indigo-urchin todo → doing
- 2026-12-09T23:20:58Z able-indigo-urchin: ran work with agent_command
- 2026-12-09T23:21:13Z able-indigo-urchin: wrote the plan
- 2026-12-09T23:22:26Z able-indigo-urchin: changed notes
- 2026-12-09T23:24:18Z able-indigo-urchin: changed summary
- 2026-12-09T23:26:07Z able-indigo-urchin: changed owner
- 2026-12-09T23:26:07Z able-indigo-urchin doing → review
- 2026-12-09T23:29:02Z upbeat-ochre-wren: ran review with agent_command
- 2026-12-09T23:31:37Z upbeat-ochre-wren: changed notes; ticked acceptance criteria
- 2026-12-09T23:31:37Z upbeat-ochre-wren review → done
