---
title: 'Broken main: runner files a fix ticket and keeps going'
status: done
labels:
  - bug
  - epic:TASK-10153
priority: high
depends_on:
  - TASK-10532
created: 2026-12-17
moved_from: TASK-QNWRPZ
---

## Description

### Why

On 2026-12-17 `chitty run` stopped on TASK-10510 because `main` failed the coverage floor (a test that only sometimes covers two branches), and did nothing until a person fixed `main` and restarted it. TASK-583 chose to stop so one broken `main` could not send ticket after ticket to `error`. The person decided on 2026-12-17 that a failing check on `main` must not stop the runner: it gets `main` fixed and carries on. TASK-10532 (the selection hold) makes the runner work only on the fix ticket while it is open.

### Change

When the runner finds that `main` fails the check (the existing branch in `_run_check`, `src/chitty/run.py`, that raises `MainCheckFailed`), it:

1. Puts the ticket back to `todo` with the `Not started` note, as today.
2. Files a ticket in the main checkout, labelled `main-check-failed` and `bug`, at the highest configured priority, titled ``main` fails the check``. Its description gives the check command, the reason, the last 30 lines of output and the run log path, and tells the agent to fix the cause without lowering thresholds, changing saved coverage records, or skipping or deleting tests. If an open ticket labelled `main-check-failed` exists (not archived, not `done` or `dropped`), it adds a note with the new details to that ticket instead.
3. Reports the failure once through the configured error reporter, prints the fix ticket's ID, and ends the run step with exit 0, so `chitty run --loop` carries on.

`docs/plan/next-action-and-runner.md` describes this in place of "stops the run".

### Out of scope

Other check failures (tickets with branch work, `doing`, `error`, review, missing check command) keep today's handling. Rerunning flaky checks.

## Acceptance Criteria

- [x] Tests that expect this path to stop the run (`tests/test_next.py::test_run_check_failure_on_todo_ticket_stops_run`, `tests/test_next.py::test_run_check_failure_on_todo_ticket_with_only_ticket_commits_stops_run`, `tests/test_next.py::test_run_names_title_when_checking`, `tests/test_command_timeout.py::test_todo_check_timeout_stops_run`) are updated, and renamed where the name says the run stops, to show: exit 0; no agent started; the ticket `todo` with the `Not started` note; stderr names the fix ticket; the error reporter ran once; `main` has one open `main-check-failed` `bug` ticket at the highest priority whose description has the check command, reason, output tail and run log path. Fails without the change.
- [x] A test calling the filing step twice shows the second call adds a note to the open ticket and files no second one. Fails without the change.
- [x] A test of `chitty run --loop` with one `todo` ticket and a failing check: the loop does not stop at the failure, and its next step starts the agent on the `main-check-failed` ticket. Fails without the change.

## Plan

Replace the main-check exception with a reported successful step that creates or updates a fix ticket in main; cover failure, deduplication and loop continuation with regression tests, then update the runner design.

## Notes

### 2026-12-17T21:12:10Z quick-coral-adder

Regression evidence: the updated todo-check test failed on the original code because run exited 1 instead of 0, reporting that main fails the check.

### 2026-12-17T21:16:13Z quick-coral-adder

Before implementation, the filing test failed because the filing step did not exist and the loop test failed because no fix agent started. The original todo failure test exited 1 rather than 0. Decided: a blank highest configured priority means no priority field, because blank represents that configured rank.

### 2026-12-17T22:03:45Z tidy-violet-wren

Reviewed: The targeted tests and make check pass. Baseline verification used the branch tests against the merge base with an absolute PYTHONPATH; all three tests failed there.
1: pass - The four updated tests pass in the ticket's .venv; test_run_check_failure_on_todo_ticket_files_fix fails on the merge base with exit 1 instead of 0, and verifies the reporter, fix ticket, output and priority.
2: pass - test_file_main_check_failure_reuses_open_ticket passes; on the merge base it fails importing the absent filing step.
3: pass - test_loop_starts_main_check_fix passes; on the merge base it fails because the agent marker is absent.

## Summary

A failing pre-work main check now restores the original ticket, files or updates a main-check-failed bug, reports the failure once, and lets the loop continue to the fix. Regression tests cover the output tail, timeout, deduplication, reporter and loop. make check and make test passed (2074 tests; coverage 93.48%).

## History

- 2026-12-17T19:25:31Z friendly-indigo-yellowhammer → planning
- 2026-12-17T19:25:40Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:26:04Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:26:06Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:26:25Z friendly-indigo-yellowhammer: changed description, acceptance criteria
- 2026-12-17T19:26:27Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:26:57Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:26:59Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:27:25Z friendly-indigo-yellowhammer: changed dependencies, description, acceptance criteria
- 2026-12-17T19:29:17Z friendly-indigo-yellowhammer planning → cold-read
- 2026-12-17T19:30:11Z friendly-indigo-yellowhammer: cold read
- 2026-12-17T19:30:13Z friendly-indigo-yellowhammer cold-read → planning
- 2026-12-17T19:30:20Z friendly-indigo-yellowhammer planning → todo
- 2026-12-17T19:30:23Z friendly-indigo-yellowhammer: renumbered from TASK-QNWRPZ
- 2026-12-17T21:06:51Z quick-coral-adder todo → doing
- 2026-12-17T21:09:32Z quick-coral-adder: ran work with agent_command
- 2026-12-17T21:09:59Z quick-coral-adder: wrote the plan
- 2026-12-17T21:12:10Z quick-coral-adder: changed notes
- 2026-12-17T21:16:13Z quick-coral-adder: changed notes
- 2026-12-17T21:22:55Z quick-coral-adder: changed summary
- 2026-12-17T21:26:28Z quick-coral-adder: changed owner
- 2026-12-17T21:26:28Z quick-coral-adder doing → review
- 2026-12-17T21:59:21Z tidy-violet-wren: ran review with agent_command
- 2026-12-17T22:03:45Z tidy-violet-wren: changed notes; ticked acceptance criteria
- 2026-12-17T22:03:45Z tidy-violet-wren review → done
