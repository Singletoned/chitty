---
title: Stop a stalled agent after two idle sessions, not six
status: done
labels:
  - epic:TASK-10153
created: 2026-12-03
moved_from: TASK-MFBHPG
---

## Description

`chitty run` continues an agent whose ticket status did not change, and stops only after `MAX_CONTINUATIONS + 1` consecutive sessions with no new non-ticket commit (`continuation_step` in `src/chitty/run.py`; `MAX_CONTINUATIONS = 5`). In the stalls seen from 2026-11-20 (TASK-370, 391, 393, 467 and others), the extra idle continuations were sessions of a few seconds that never recovered, so they only added cost and delay. Two idle sessions in a row is already a clear stall.

Change, in `src/chitty/run.py`:

- Set `MAX_CONTINUATIONS = 1`, so the runner stops after two consecutive sessions with no new non-ticket commit. Progress still resets the count (`continuation_step` is unchanged).
- Make the stop message grammatical for one: `after 1 continuation with no new work committed` (singular), `after 0 continuations` and `after 2 continuations` stay plural (`"continuation" if idle == 1 else "continuations"`).
- Update `docs/plan/next-action-and-runner.md`, which says `MAX_CONTINUATIONS` is 5.
- Update the existing tests in `tests/test_run_continue.py` that count invocations or quote `after 5 continuations`.

Out of scope: asking the stalled agent why it stopped (TASK-10262), and a cap on total sessions.

## Acceptance Criteria

- [ ] `tests/test_run_continue.py::test_unchanged_ticket_is_continued_once_then_fails` (renamed from `test_unchanged_ticket_is_continued_five_times_then_fails`): a fake agent that never changes the ticket (`NO_CHANGE`) ends `doing → error` after 2 invocations, and the note contains ``is still `doing` after 1 continuation with no new work committed``.
- [ ] In `tests/test_run_continue.py`, `test_notes_are_not_progress` and `test_stall_without_commits_stops_and_leaves_todo` expect 2 invocations and `test_amended_commit_is_not_progress` expects 3 (1 productive + 2 idle); `test_notes_are_not_progress` quotes `after 1 continuation` instead of `after 5 continuations`.
- [ ] Regression tests: `tests/test_run_continue.py::test_productive_sessions_continue` (8 productive sessions still continue), `tests/test_run_continue.py::test_command_without_prompt_is_not_continued` and `tests/test_continuation_step.py` pass.

## Plan

Update stall invocation and message tests first and verify they fail; reduce the continuation limit, pluralize the message, update the runner plan, and run checks and regression tests.

## Notes

### 2026-12-03T10:07:33Z nimble-dusky-ibis

Before the fix, the four updated stall tests failed: idle cases ran 6 sessions instead of 2, and the amended-commit case ran 7 instead of 3.

### 2026-12-03T10:16:37Z nimble-yellow-vole

Reviewed: The continuation limit, message and plan match the requested change; `make check` passes.
1: pass - `.venv/bin/pytest -q tests/test_run_continue.py tests/test_continuation_step.py` passes; with the changed tests applied at the merge base, `test_unchanged_ticket_is_continued_once_then_fails` fails with 6 invocations instead of 2.
2: pass - The same pytest run passes; at the merge base, `test_notes_are_not_progress` and `test_stall_without_commits_stops_and_leaves_todo` each fail with 6 instead of 2 invocations, and `test_amended_commit_is_not_progress` fails with 7 instead of 3.
3: pass - `.venv/bin/pytest -q tests/test_run_continue.py tests/test_continuation_step.py` reports 11 passed, including all specified regression tests.

## Summary

Reduced the idle continuation limit to one, corrected singular and plural stop messages, and updated runner documentation and tests. The four changed stall tests failed before the fix; the continuation test files and make check pass.

## History

- 2026-12-03T07:48:50Z plan-loop → planning
- 2026-12-03T07:48:59Z plan-loop: changed description
- 2026-12-03T07:48:59Z plan-loop planning → cold-read
- 2026-12-03T07:49:41Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:49:41Z plan-loop cold-read → planning
- 2026-12-03T07:49:44Z plan-loop planning → cold-read
- 2026-12-03T07:52:09Z plan-loop cold-read → to-approve
- 2026-12-03T07:52:14Z plan-loop: renumbered from TASK-MFBHPG
- 2026-12-03T09:50:16Z human: changed owner
- 2026-12-03T09:50:16Z human to-approve → todo
- 2026-12-03T10:04:44Z nimble-dusky-ibis todo → doing
- 2026-12-03T10:06:58Z nimble-dusky-ibis: wrote the plan
- 2026-12-03T10:07:33Z nimble-dusky-ibis: changed notes
- 2026-12-03T10:08:23Z nimble-dusky-ibis: changed summary
- 2026-12-03T10:12:26Z nimble-dusky-ibis doing → review
- 2026-12-03T10:16:37Z nimble-yellow-vole: changed notes
- 2026-12-03T10:16:37Z nimble-yellow-vole review → done
- 2026-12-06T13:27:11Z plan-loop: changed acceptance criteria
