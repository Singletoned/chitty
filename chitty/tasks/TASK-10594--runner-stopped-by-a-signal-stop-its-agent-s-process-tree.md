---
title: "Runner stopped by a signal: stop its agent's process tree"
status: done
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-VDFD72
---

## Description

When `chitty run` is interrupted or terminated, its agent can keep running. The next `chitty run` then claims the same ticket and works in the same worktree. This happened to `TASK-10506` on 2026-12-17: the second run broke the first agent's tests.

Checked on 2026-12-21 with an agent that ignores `SIGINT`: it outlives the runner after Ctrl-C and after `SIGTERM`. `_run_agent` in `src/chitty/run.py` stops the process tree only on a timeout, and nothing handles `SIGTERM`. `run_logged` in `src/chitty/commands.py` kills only the direct child, which can leave test processes running.

### Change

`_run_agent` runs every agent session, and `run_logged` runs every `setup`, `check` and landing check. While either has a command running, handle `SIGINT`, `SIGTERM` and `SIGHUP`:

- Stop the command and its descendants with the existing `terminate_process_tree`, then raise `KeyboardInterrupt`. The runner already turns that into `interrupted during <phase>` and exit 130.
- Ignore further signals from the first one until the tree is stopped.
- If `SIGHUP` was already ignored (`nohup`), leave it ignored.
- If either function raises for any other reason while its command runs, such as a failed `git status` in the idle check, stop the tree too.

Python can set handlers only in the main thread. `src/chitty/store.py` also calls `run_logged`, for `format` and `check` when a ticket moves to review. From the CLI those commands get the same handling, and the `KeyboardInterrupt` then goes where Ctrl-C's goes today. The MCP server or web page may make the call in another thread: there, set no handlers and run the command as today.

Restore the earlier handlers when the command ends. At any other time signals act as they do today.

Update the timeout and Ctrl-C text in `docs/plan/next-action-and-runner.md`. The agent stays in the runner's process group, so stop the tree, not the group.

### Out of scope

- The `--loop` parent, `SIGKILL` and planning sessions, which have their own tickets.
- Descendants whose parent has already exited, which the process table no longer links to the agent.
- Stopping the process trees of the `error_source` and triage commands.

No property test: the three signals are a fixed set, each tested directly.

## Acceptance Criteria

- [ ] Each of `SIGINT`, `SIGTERM` and `SIGHUP`, sent only to the `chitty run` process while an agent that ignores `SIGINT` and its child are running, makes the run exit 130 with `interrupted during agent` and call `error_reporter` with the phase `agent`, with neither process alive afterwards: `tests/test_run_interrupt.py::test_signal_stops_agent_tree`.
- [ ] Each of the three signals during the `check` command, and `SIGTERM` during `setup`, exits 130 with `interrupted during <phase>`, with the command and its child both gone: `tests/test_run_interrupt.py::test_signal_stops_command_tree`.
- [ ] No agent or child is left running after a second `SIGTERM` while the runner stops an agent and child that both ignore `SIGTERM` (`tests/test_run_interrupt.py::test_second_signal_still_stops_agent`), or after the idle check raises (`tests/test_run_interrupt.py::test_idle_check_error_stops_agent`).
- [ ] Regression tests: a run started with `SIGHUP` ignored carries on to a normal finish after `SIGHUP`: `tests/test_run_interrupt.py::test_ignored_hangup_stays_ignored`.
- [ ] Regression tests: after `_run_agent` and `run_logged` return, and after they raise, the handlers for the three signals are the ones set before the call: `tests/test_run_interrupt.py::test_signal_handlers_are_restored`. `run_logged` still runs a command when called outside the main thread: `tests/test_run_interrupt.py::test_run_logged_works_in_a_thread`.

## Plan

Add shared scoped signal handling and process-tree cleanup for agent and logged commands, preserving ignored hangups and thread behavior. Exercise signals, exception cleanup and handler restoration with focused tests, update runner documentation, and run checks.

## Notes

### 2026-12-22T00:49:38Z zesty-fawn-falcon

Before the fix, test_exception_stops_command_tree failed because run_logged killed only the direct child instead of calling terminate_process_tree.

### 2026-12-22T00:57:00Z zesty-fawn-falcon

Signal tests with TERM-resistant agent trees exposed a cleanup timing bug: terminate_process_tree sometimes passes a negative remaining grace period to time.sleep, raising ValueError instead of completing cleanup. Fixing the deadline calculation and keeping the reproducing cases.

### 2026-12-22T01:04:03Z zesty-fawn-falcon

Against pre-change commit a6f1449b8 in a disposable worktree, all nine signal and idle-error cases failed; the worktree was removed. Full make test passed: 2325 tests and 791 subtests; make check passed.

### 2026-12-22T01:07:29Z zesty-fawn-falcon

The review transition check was interrupted by the command timeout after 180 seconds, not by a reported test failure; rerunning it with enough time for the full suite.

### 2026-12-22T01:27:33Z plucky-jade-heron

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10594`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10594-20261222011424127063Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-22T02:23:25Z lively-teal-urchin

Triaged the review preflight failure in `.worktrees/task-10594/.chitty/check.log` (2026-12-22). In `test_managed_process_stops_tree`, the `SIGINT` and `SIGTERM` variants observed `ready` before the worker finished writing the two PIDs, then failed with `assert 0 == 2`. Fix readiness publication in this ticket's tests (write a temporary file and rename it atomically); check the other PID-bearing readiness files in `tests/test_run_interrupt.py` for the same race. The separate failure of `test_landing_check_timeout_records_error_without_advancing_main` occurred because the fixture's setup command timed out after one second, before review or landing. The fixture issue is tracked in `TASK-10615` (Isolate the landing timeout test from review setup).

### 2026-12-22T10:17:01Z eager-ochre-ibis

Check failed before this session: check exited with status 2; output in `.chitty/check.log`

### 2026-12-22T10:29:34Z eager-ochre-ibis

Published all PID-bearing readiness files atomically to prevent readers seeing empty files. Focused interrupt tests passed; make check and make test passed (2338 tests, 791 subtests).

### 2026-12-22T10:38:59Z upbeat-teal-toad

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10594`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10594-20261222103040687540Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-22T13:59:20Z brisk-violet-badger

The failed preflight's retained JUnit report identifies `test_wait_for_timeout_kills_and_reports_running_process`: cleanup reused the deliberately shortened 0.1-second wait timeout. The fix, `416ed9002` (Give run-lock cleanup its own timeout), is already in this branch. The latest preflight passed `make check test`: 2354 tests, 791 subtests, and coverage 94.33%.

### 2026-12-22T14:14:13Z plucky-umber-wren

Reviewed: Focused interrupt suite passed (16 tests); make check passed. Replayed the nine non-regression cases with the branch test file against the merge base in a detached worktree, then removed it.
1: pass - test_signal_stops_agent_tree passed for all three signals; on the base SIGINT left both processes alive and SIGTERM/SIGHUP exited -15/-1 rather than 130.
2: pass - test_signal_stops_command_tree passed all four cases; on the base SIGINT left a child alive and the other cases exited -15/-1 rather than 130.
3: pass - test_second_signal_still_stops_agent and test_idle_check_error_stops_agent passed; on the base the runner exited -15 and the idle error left both processes alive, respectively.
4: pass - test_ignored_hangup_stays_ignored passed.
5: pass - test_signal_handlers_are_restored, test_exception_stops_command_tree and test_run_logged_works_in_a_thread passed.

## Summary

Agent sessions and logged commands stop their process trees on interruption or errors, restore signal handlers, preserve ignored SIGHUP and support calls from worker threads. Added signal, cleanup and regression coverage and fixed a negative grace-period sleep exposed by the tests.

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:34Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:34Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-VDFD72
- 2026-12-21T21:23:08Z plan-loop to-plan → planning
- 2026-12-21T21:26:28Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T21:26:33Z plan-loop planning → cold-read
- 2026-12-21T21:27:01Z plan-loop: cold read
- 2026-12-21T21:27:03Z plan-loop cold-read → planning
- 2026-12-21T21:27:30Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:27:36Z plan-loop planning → cold-read
- 2026-12-21T21:28:03Z plan-loop: cold read
- 2026-12-21T21:28:05Z plan-loop cold-read → planning
- 2026-12-21T21:28:21Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:28:23Z plan-loop planning → cold-read
- 2026-12-21T21:28:49Z plan-loop: cold read
- 2026-12-21T21:28:50Z plan-loop cold-read → planning
- 2026-12-21T21:29:03Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:30:39Z plan-loop planning → cold-read
- 2026-12-21T21:37:09Z plan-loop: cold read
- 2026-12-21T21:37:12Z plan-loop cold-read → planning
- 2026-12-21T21:37:32Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:37:39Z plan-loop planning → cold-read
- 2026-12-21T21:38:08Z plan-loop: cold read
- 2026-12-21T21:38:10Z plan-loop cold-read → planning
- 2026-12-21T21:38:57Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:38:58Z plan-loop planning → cold-read
- 2026-12-21T21:39:25Z plan-loop: cold read
- 2026-12-21T21:39:26Z plan-loop cold-read → planning
- 2026-12-21T21:39:34Z plan-loop: changed description
- 2026-12-21T21:39:37Z plan-loop planning → cold-read
- 2026-12-21T21:40:07Z plan-loop: cold read
- 2026-12-21T21:40:08Z plan-loop cold-read → planning
- 2026-12-21T21:40:21Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:40:24Z plan-loop planning → cold-read
- 2026-12-21T21:40:45Z plan-loop: cold read
- 2026-12-21T21:40:46Z plan-loop cold-read → planning
- 2026-12-21T21:42:42Z plan-loop planning → to-approve
- 2026-12-21T23:21:34Z human to-approve → todo
- 2026-12-22T00:43:49Z zesty-fawn-falcon todo → doing
- 2026-12-22T00:49:04Z zesty-fawn-falcon: ran work with agent_command
- 2026-12-22T00:49:21Z zesty-fawn-falcon: wrote the plan
- 2026-12-22T00:49:38Z zesty-fawn-falcon: changed notes
- 2026-12-22T00:57:00Z zesty-fawn-falcon: changed notes
- 2026-12-22T01:04:03Z zesty-fawn-falcon: changed notes, summary
- 2026-12-22T01:07:29Z zesty-fawn-falcon: changed notes
- 2026-12-22T01:13:54Z zesty-fawn-falcon: changed owner
- 2026-12-22T01:13:54Z zesty-fawn-falcon doing → review
- 2026-12-22T01:27:33Z plucky-jade-heron: changed notes
- 2026-12-22T01:27:33Z plucky-jade-heron review → error
- 2026-12-22T02:23:25Z lively-teal-urchin: changed notes
- 2026-12-22T10:17:01Z eager-ochre-ibis: changed notes
- 2026-12-22T10:17:04Z eager-ochre-ibis: ran work with agent_command
- 2026-12-22T10:29:34Z eager-ochre-ibis: changed owner, notes
- 2026-12-22T10:29:34Z eager-ochre-ibis error → review
- 2026-12-22T10:38:59Z upbeat-teal-toad: changed notes
- 2026-12-22T10:38:59Z upbeat-teal-toad review → error
- 2026-12-22T13:52:34Z brisk-violet-badger: ran work with agent_command
- 2026-12-22T13:59:20Z brisk-violet-badger: changed owner, notes
- 2026-12-22T13:59:20Z brisk-violet-badger error → review
- 2026-12-22T14:11:59Z plucky-umber-wren: ran review with agent_command
- 2026-12-22T14:14:13Z plucky-umber-wren: changed notes
- 2026-12-22T14:14:13Z plucky-umber-wren review → done
