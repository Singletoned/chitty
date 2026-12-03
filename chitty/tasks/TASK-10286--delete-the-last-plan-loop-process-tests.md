---
title: Delete the last plan loop process tests
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10285
created: 2026-12-03
moved_from: TASK-W4BGXN
---

## Description

Decided with the person, 2026-12-03: `tests/test_plan_loop.py` (92 s of a 1,497 s suite) keeps only pure tests. Where part of a slow test can be pure, move that logic into a pure function and test it there; delete the rest. "Pure" here means no process, server or Git; a temporary directory is fine. This ticket finishes the job.

- Extract `session_arguments(agent, session, task_id, prompt)` from `run` in `scripts/plan_loop.py`: the command that starts a new session.
- Test `hold_session_lock` directly: while one block holds a ticket's lock, a second gets `False`; after it ends, `True`.
- Delete every remaining test that starts a process: `test_loop_repeats_until_non_zero`, `test_claims_ticket_and_starts_session`, `test_resume_runs_session_interactively`, `test_run_skips_locked_answered_record` and `test_resume_refuses_running_session`. Delete the `loop` and `resumable` fixtures, `PlanLoop`, the fake agents (`AGENT`, `RESUMING_AGENT`), `answered`, `join_record`, the test helper `resume`, `SCRIPT`, `CHITTY` and every import left unused. Accepted losses: the checks that `--loop` stops on failure, that claiming makes the worktree and branch, and that `resume` runs interactively.

Out of scope: any change in what the script does; moving the loop into Chitty (`TASK-10157`). Two fixed cases, so no property.

## Acceptance Criteria

- [x] In `tests/test_plan_loop.py`: `test_session_arguments` (the result is the agent command list, then `--session-id`, `--name` with `plan <ID>`, and `-p` with their values) fails when `session_arguments` returns `[]`, and `test_session_lock` passes (regression test).
- [x] `git grep -nE 'subprocess|urlopen|def loop|def resumable' tests/test_plan_loop.py` prints nothing, `make check` passes, and `.venv/bin/pytest -q -n 0 tests/test_plan_loop.py` passes in under 10 s.

## Plan

Extract the unchanged session command into a pure helper, replace process-based tests and their fixtures with direct command and lock tests, verify the command test against an empty implementation, then format, check and time the focused suite.

## Notes

### 2026-12-03T21:21:43Z sunny-coral-puffin

The session arguments test failed as expected when the new helper returned an empty list, then passed with the extracted command.

### 2026-12-03T21:26:24Z brisk-fawn-heron

Reviewed: The extraction preserves the command and removes the process tests.
1: pass - Focused suite passes the lock regression; in a temporary worktree replacing session_arguments with return [] made pytest -q -n 0 tests/test_plan_loop.py::test_session_arguments fail with AssertionError: assert [] == [...], exit 1.
2: pass - git grep -nE 'subprocess|urlopen|def loop|def resumable' tests/test_plan_loop.py printed nothing; make check passed; .venv/bin/pytest -q -n 0 tests/test_plan_loop.py passed 18 tests in 0.15s.

## Summary

Extracted session command construction and replaced the remaining process tests with direct argument and lock tests. Focused suite: 18 passed in 0.18 s; make check passed.

## History

- 2026-12-03T15:28:59Z plan-loop → planning
- 2026-12-03T15:29:17Z plan-loop planning → cold-read
- 2026-12-03T15:30:54Z plan-loop: changed description, acceptance criteria
- 2026-12-03T15:30:54Z plan-loop cold-read → planning
- 2026-12-03T15:31:22Z plan-loop planning → cold-read
- 2026-12-03T15:31:26Z plan-loop cold-read → to-approve
- 2026-12-03T15:31:32Z plan-loop: renumbered from TASK-W4BGXN
- 2026-12-03T19:33:38Z human: changed owner
- 2026-12-03T19:33:38Z human to-approve → todo
- 2026-12-03T21:12:44Z sunny-coral-puffin todo → doing
- 2026-12-03T21:21:05Z sunny-coral-puffin: wrote the plan
- 2026-12-03T21:21:43Z sunny-coral-puffin: changed notes, summary
- 2026-12-03T21:23:20Z sunny-coral-puffin doing → review
- 2026-12-03T21:26:24Z brisk-fawn-heron: changed notes; ticked acceptance criteria
- 2026-12-03T21:26:24Z brisk-fawn-heron review → done
