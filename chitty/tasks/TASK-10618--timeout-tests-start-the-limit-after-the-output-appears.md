---
title: 'Timeout tests: start the limit after the output appears'
status: done
labels:
  - bug
priority: high
created: 2026-12-22
moved_from: TASK-NFQ5XC
---

## Description

Five tests start a process with a one- or two-second limit, then expect output or a file that the process writes. The limit starts when the process is launched. On a busy machine it can stop the process before it writes anything, and the test fails.

- `tests/test_command_timeout.py::test_logged_timeout_and_disabled_timeout`
- `tests/test_review_merge.py::test_landing_check_timeout_records_error_without_advancing_main`
- `tests/test_run_log.py::test_timeout`
- `tests/test_run_agent_output.py::test_timeout_retains_output`
- `tests/test_run_timeout.py::test_timeout_terminates_agent_and_child_but_preserves_process_group`

On 2026-12-22 all five failed when every process they started took three seconds longer to start, and passed without the delay.

Change the tests so that the limit cannot expire until the process has written what the test expects. A real process must still run and be stopped by the real timeout code, and each test keeps its present assertions.

Do not lengthen the limits, retry, or change production code.

No property test: this is a small fixed set of tests.

## Acceptance Criteria

- [x] Each of the five tests passes when the script it runs first sleeps for three seconds. The old version of each test fails with the same sleep. The sleep is a temporary change to prove the fix: do not commit it.

## Plan

Gate the test-side timeout clocks or waits on the expected output or PID file, retaining the real subprocesses and timeout paths. Prove the original tests fail and the revised tests pass with a temporary three-second startup delay, then remove the delay and run checks.

## Notes

### 2026-12-22T17:06:01Z nimble-maroon-toad

Baseline: all five named tests failed with a temporary three-second sleep before the expected output or PID file (pytest: 5 failed); delay removed.

### 2026-12-22T17:11:51Z nimble-maroon-toad

With the same temporary three-second startup delay, all five revised tests passed (5 passed); the delay was removed. Without the delay, all five pass; make check and make test pass (2386 tests). Decided: use test-only readiness-gated clocks for agents and readiness-gated process launch for commands, because both preserve the real timeout and process termination paths.

### 2026-12-22T18:11:39Z quick-jade-badger

Reviewed: Timeout tests retain real subprocesses and timeout paths; make check passed.
1: pass - With a temporary three-second sleep, the original five tests failed (pytest: 5 failed: missing markers or PID file). The revised command test passed in the combined run; the revised landing test passed separately (1 passed), and the remaining revised tests passed together (3 passed). The combined revised run timed out after 180 seconds after printing one pass; its cause is unknown, so an investigation was filed as suggestion 6f28979126894b418b2e436737036734. Temporary changes were removed with the detached worktree.

## Summary

Made all five timeout tests wait for their asserted output or PID file before their timeout begins. Verified each fails before and passes after the change with a temporary three-second startup delay; make check and make test pass.

## History

- 2026-12-22T16:45:32Z tidy-ochre-adder → backlog
- 2026-12-22T16:45:32Z tidy-ochre-adder: changed notes
- 2026-12-22T16:45:52Z tidy-ochre-adder: replaced notes; changed title, labels, priority, description, acceptance criteria
- 2026-12-22T16:45:52Z tidy-ochre-adder backlog → planning
- 2026-12-22T16:46:07Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:46:50Z tidy-ochre-adder: cold read
- 2026-12-22T16:46:51Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:49:42Z tidy-ochre-adder planning → todo
- 2026-12-22T16:49:47Z tidy-ochre-adder: renumbered from TASK-NFQ5XC
- 2026-12-22T16:58:26Z nimble-maroon-toad todo → doing
- 2026-12-22T17:04:01Z nimble-maroon-toad: ran work with agent_command
- 2026-12-22T17:04:31Z nimble-maroon-toad: wrote the plan
- 2026-12-22T17:06:01Z nimble-maroon-toad: changed notes
- 2026-12-22T17:11:51Z nimble-maroon-toad: changed notes, summary
- 2026-12-22T17:14:49Z nimble-maroon-toad: changed owner
- 2026-12-22T17:14:49Z nimble-maroon-toad doing → review
- 2026-12-22T17:53:52Z quick-jade-badger: ran review with agent_command
- 2026-12-22T18:11:39Z quick-jade-badger: changed notes; ticked acceptance criteria
- 2026-12-22T18:11:39Z quick-jade-badger review → done
