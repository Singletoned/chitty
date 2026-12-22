---
title: 'Timeout tests: start the limit after the output appears'
status: todo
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

- [ ] Each of the five tests passes when the script it runs first sleeps for three seconds. The old version of each test fails with the same sleep. The sleep is a temporary change to prove the fix: do not commit it.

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
