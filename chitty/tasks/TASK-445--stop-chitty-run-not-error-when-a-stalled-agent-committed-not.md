---
title: Stop `chitty run`, not `error`, when a stalled agent committed nothing
status: done
labels:
  - epic:TASK-10149
created: 2026-11-19
---

## Description

When a work agent exits 0 every session without committing anything, the runner continues it (up to `MAX_CONTINUATIONS`), then `_agent_sessions` in `src/chitty/run.py` raises a plain `ChittyError`: "`TASK-N` is still `doing` after N continuations with no new work committed". The `except ChittyError` in `_run_ticket_with_log` moves the ticket to `error`, and `chitty run --errors` then gives a whole unimplemented ticket to a repair agent. In echonomicon TASK-161 the cause was a misconfigured `agent_command` that did nothing; the repair agent stopped halfway.

An agent session that fails before anything is committed already gets better handling (TASK-486): `_run_ticket_with_log` records `head` just before calling `_agent_sessions`, and its `except AgentSessionFailed` clause, if `HEAD` still equals `head`, restores the selected status, writes no note, leaves uncommitted files alone and raises `AgentStartFailed` ("agent failed before committing anything; `TASK-N` left at `<status>`: ..."), which stops the run with exit 1.

Give a work-mode stall the same handling: add a `ChittyError` subclass (for example `AgentStalled`), raise it for the stall only when `action.mode == "work"`, and widen the clause to `except (AgentSessionFailed, AgentStalled)`. A `doing` ticket is likewise left `doing`. Stopping the run (not just returning to `todo`) matters: a broken agent command would otherwise stall on every ticket in turn.

Unchanged: a stall where the agent made any commit, even an empty one or a note, still goes to `error`; review-mode stalls still go to `error`. Repair sessions cannot stall (`_agent_sessions` returns as soon as a repair ticket is still `error`). The repair prompt is out of scope.

Also update the continuation bullet in `docs/plan/next-action-and-runner.md`: it says "fail with `was unchanged`"; say instead that the runner fails with "still `<status>` after N continuations with no new work committed", recorded as `error` unless a work agent committed nothing, which stops the run as above.

No property test: this is runner behaviour around external agent processes with no pure core; the condition is one `HEAD` comparison.

## Acceptance Criteria

- [x] New test `tests/test_run_continue.py::TestRunContinue::test_stall_without_commits_stops_and_leaves_todo`: a `todo` ticket whose fake agent (a new script, since `FAKE_AGENT` always commits; the command keeps `{prompt}`) only logs its argv and exits 0. `chitty run --ticket <ID>` exits 1 after 6 agent invocations; stderr contains "agent failed before committing anything; <ID> left at todo" and "with no new work committed"; the ticket is `todo` on its branch and in `chitty show`, with no `Runner error` note.
- [x] Regression tests: in `tests/test_run_continue.py::TestRunContinue`, `test_unchanged_ticket_is_continued_five_times_then_fails`, `test_notes_are_not_progress` and `test_command_without_prompt_is_not_continued` (agents that commit still go to `error`); `tests/test_run_errors_on_branch.py::TestRunErrorsOnBranch::test_agent_start_failure_on_todo_stops_and_leaves_todo`.

## Plan

Add a failing runner test for a no-commit work stall, then route that stall through existing agent-start failure handling. Update runner documentation and verify the requested regressions and full checks.

## Notes

### 2026-12-02T13:14:37Z friendly-hazel-lapwing

Before the fix, the new no-commit stall test failed: the run exited 0 and moved the ticket to error instead of exiting 1.

### 2026-12-02T13:17:41Z friendly-hazel-lapwing

Full check exposed existing runner tests whose no-op fake agents depended on the old error outcome; updating those fixtures and expectations to preserve their intended coverage.

### 2026-12-02T13:30:11Z able-dusky-ibis

Reviewed: implementation and complete diff checked; make check passed (1580 tests).
1: pass - test_stall_without_commits_stops_and_leaves_todo passes; applying its test to the merge base and running pytest failed with exit 0 instead of 1 and doing → error.
2: pass - all four requested regression tests passed with pytest.

## Summary

Work-agent stalls without commits now stop the run and restore the selected status; committed-work and review stalls still become errors. Added a failing-before-fix regression and updated existing runner tests and documentation. make check passes.

## History

- 2026-11-19T20:55:18Z sunny-white-dormouse → backlog
- 2026-11-19T20:55:19Z sunny-white-dormouse: changed notes
- 2026-11-30T20:29:23Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:18Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:04Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:39:21Z plan-loop: changed owner
- 2026-12-01T23:39:21Z plan-loop to-plan → planning
- 2026-12-01T23:40:29Z plan-loop: changed title, description
- 2026-12-01T23:40:39Z plan-loop: changed acceptance criteria
- 2026-12-01T23:40:39Z plan-loop planning → cold-read
- 2026-12-01T23:41:38Z plan-loop: changed description
- 2026-12-01T23:41:40Z plan-loop: changed acceptance criteria
- 2026-12-01T23:42:40Z plan-loop: replaced notes; changed description
- 2026-12-01T23:42:40Z plan-loop cold-read → planning
- 2026-12-01T23:42:42Z plan-loop planning → to-approve
- 2026-12-02T11:11:15Z human: changed owner
- 2026-12-02T11:11:15Z human to-approve → todo
- 2026-12-02T13:11:47Z friendly-hazel-lapwing todo → doing
- 2026-12-02T13:14:06Z friendly-hazel-lapwing: wrote the plan
- 2026-12-02T13:14:37Z friendly-hazel-lapwing: changed notes
- 2026-12-02T13:17:41Z friendly-hazel-lapwing: changed notes
- 2026-12-02T13:21:57Z friendly-hazel-lapwing: changed summary
- 2026-12-02T13:24:03Z friendly-hazel-lapwing doing → review
- 2026-12-02T13:30:11Z able-dusky-ibis: changed notes; ticked acceptance criteria
- 2026-12-02T13:30:11Z able-dusky-ibis review → done
