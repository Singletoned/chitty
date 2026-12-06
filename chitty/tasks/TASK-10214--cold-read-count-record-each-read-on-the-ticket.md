---
title: 'Cold-read count: record each read on the ticket'
status: done
labels:
  - bug
  - epic:cold-read-route
created: 2026-12-02
---

## Description

`chitty check` warns `<N> cold reads; simplify or split instead of another read` once a ticket has more than `MAX_COLD_READS` (2) cold reads since its last title change. Today `cold_reads_since_retitle` in `src/chitty/check.py` counts status moves into `cold-read`, not reads, so a planner who moved a ticket to `cold-read` without running a reader got a false warning.

Decided by the person: record each cold read on the ticket, and make `chitty cold-read <ID>` the only way to start a reader (the hand-started route is removed by a separate ticket). This ticket does the recording and counting.

Change:

- Add an internal `Edit` field `cold_read: bool = False` in `src/chitty/store.py`, beside `skip_current_version` (not exposed in the CLI or MCP). `_history_action` emits the action `cold read` for it, and `_edit_stored` writes that event when the field is set, even though nothing else in the ticket changes. `is_empty` already counts it as a change.
- Add `Repo.record_cold_read(task_id)`, which is `edit_current(task_id, Edit(cold_read=True))`, so it finds the ticket, checks and commits exactly as an edit does.
- `cold_read` in `src/chitty/run.py` calls it after the reader exits 0, and not after a non-zero exit. If recording fails, the command fails with that error. The planner's process writes the event, not the reader, so this still works once readers run read-only (`TASK-561`).
- `cold_reads_since_retitle` counts event actions equal to `cold read` (after the existing split on `"; "`) instead of moves into `cold-read`. A title change still resets the count. The warning text and limit stay the same.
- Tests that build moves into `cold-read` to trigger the warning switch to `cold read` events: `tests/test_check_ticket_size.py::test_retitle_resets_warning`, `tests/test_check_ticket_size.py::test_limits` and `tests/test_status_to_approve.py::test_move_to_approve_is_checked_like_todo`. `tests/test_cold_read_command.py::test_runs_reader_with_prompt_and_checkout_executable_without_writes` expects no ticket writes; rename it and its docstring and make it expect the one new event.

Out of scope: removing the hand-started route and setting `cold_read_command` here (separate tickets); removing the `cold-read` status; changing `MAX_COLD_READS`.

## Acceptance Criteria

- [x] New test `tests/test_cold_read_command.py::test_records_successful_read`, parametrized over reader exit codes 0 and 3 (no property: the reader is an external process with two branches): after `chitty cold-read TASK-1`, the ticket has one `cold read` History event for exit 0 and none for exit 3, and the command exits with the reader code. It fails today, because no event is written.
- [x] The Hypothesis property `tests/test_check_ticket_size.py::test_cold_reads_since_retitle` also draws `cold read` events, and expects only those to count, reset by a title change. It fails today, because moves into `cold-read` are counted.
- [x] Regression tests: the updated tests named in the description, the rest of `tests/test_cold_read_command.py`, and `make test` pass.

## Plan

Add failing command and counting tests, then record successful reads through the existing edit history and count those events; update regression fixtures and run formatting and checks.

## Notes

### 2026-12-02T15:48:17Z kind-ebony-gannet

Suggestion origin: chitty

### 2026-12-06T13:29:33Z tidy-amber-heron

Before the fix, the successful-reader test failed because no event was recorded, and the counting property failed on a status transition; the nonzero-reader case passed.

### 2026-12-06T13:40:06Z upbeat-indigo-yellowhammer

Reviewed: implementation and complete branch diff checked.
1: pass - make test passes; on merge-base with branch tests, PYTHONPATH=<merge-base>/src TEST_TIER=check .venv/bin/pytest -q tests/test_cold_read_command.py::test_records_successful_read failed for exit 0 (0 events, expected 1), and exit 3 passed.
2: pass - make test passes; the same merge-base pytest run of tests/test_check_ticket_size.py::test_cold_reads_since_retitle failed on a move to cold-read (1, expected 0).
3: pass - make test: 1751 passed, 750 subtests passed.

## Summary

Successful cold-read commands now record a history event; warnings count those events since the last retitle instead of status transitions. Tests cover successful and failed readers and the counting rule. make check and make test pass.

## History

- 2026-12-02T15:48:16Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:17Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:27Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:28Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:02:27Z plan-loop: changed owner
- 2026-12-02T20:02:27Z plan-loop to-plan → planning
- 2026-12-02T20:03:21Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:03:21Z plan-loop planning → cold-read
- 2026-12-02T20:04:03Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:04:03Z plan-loop cold-read → planning
- 2026-12-02T20:04:09Z plan-loop planning → to-approve
- 2026-12-05T23:33:06Z plan-loop: changed title, description, acceptance criteria
- 2026-12-05T23:33:06Z plan-loop to-approve → planning
- 2026-12-05T23:58:06Z plan-loop: changed title, description, acceptance criteria
- 2026-12-05T23:58:06Z plan-loop planning → cold-read
- 2026-12-05T23:58:42Z plan-loop: changed labels
- 2026-12-05T23:59:37Z plan-loop: changed description, acceptance criteria
- 2026-12-05T23:59:37Z plan-loop cold-read → planning
- 2026-12-05T23:59:45Z plan-loop planning → cold-read
- 2026-12-06T00:00:45Z plan-loop: changed description
- 2026-12-06T00:00:45Z plan-loop cold-read → planning
- 2026-12-06T00:00:54Z plan-loop planning → to-approve
- 2026-12-06T13:14:54Z human: changed owner
- 2026-12-06T13:14:54Z human to-approve → todo
- 2026-12-06T13:26:35Z tidy-amber-heron todo → doing
- 2026-12-06T13:28:47Z tidy-amber-heron: wrote the plan
- 2026-12-06T13:29:33Z tidy-amber-heron: changed notes
- 2026-12-06T13:32:35Z tidy-amber-heron: changed summary
- 2026-12-06T13:34:28Z tidy-amber-heron: changed owner
- 2026-12-06T13:34:28Z tidy-amber-heron doing → review
- 2026-12-06T13:40:06Z upbeat-indigo-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-06T13:40:06Z upbeat-indigo-yellowhammer review → done
