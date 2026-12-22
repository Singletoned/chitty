---
title: 'Agent run tests: do not count process start-up time'
status: todo
labels:
  - bug
priority: high
created: 2026-12-22
moved_from: TASK-SXMFMM
---

## Description

Two tests of `_run_agent` measure time from when the process is launched, so slow start-up on a busy machine makes them fail. On 2026-12-22 both failed when every process they started took three seconds longer to start, and passed without the delay.

- `tests/test_run_timeout.py::test_agent_changing_worktree_is_not_idle`: the agent counts as idle after two seconds without a change, and start-up uses up that time before its first change. In the test, hold the clock that `_run_agent` reads until the agent has made its first change. After that the clock runs normally, so the real two-second idle rule applies while the agent keeps changing a file for longer than two seconds. Production still counts start-up as idle time; that does not change.
- `tests/test_run_agent_output.py::test_descendant_does_not_hold_call_open`: the call must return within three seconds, which includes starting the agent. Instead, keep the agent's child running until the test releases it, and check that the child is still running when the call returns. The test must still reject its wrong implementation, `waits_for_descendant`, which must not hang.

Do not lengthen the limits, retry, or change production code.

No property test: this is a small fixed set of tests.

## Acceptance Criteria

- [ ] `tests/test_run_timeout.py::test_agent_changing_worktree_is_not_idle` passes when the agent script first sleeps for three seconds, and the old version fails with the same sleep. It fails if the agent stops changing the file for over two seconds after its first change.
- [ ] `tests/test_run_agent_output.py::test_descendant_does_not_hold_call_open` asserts that the child is running when `_run_agent` returns, and rejects `waits_for_descendant`. It passes when the agent script first sleeps for three seconds, and the old version fails with the same sleep.
- [ ] The added sleeps and pauses are temporary changes to prove the fix, and are not committed.

## History

- 2026-12-22T16:45:35Z tidy-ochre-adder → planning
- 2026-12-22T16:45:54Z tidy-ochre-adder: changed acceptance criteria
- 2026-12-22T16:46:07Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:46:34Z tidy-ochre-adder: cold read
- 2026-12-22T16:46:35Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:47:09Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:47:29Z tidy-ochre-adder: cold read
- 2026-12-22T16:47:31Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:48:06Z tidy-ochre-adder: changed description, acceptance criteria
- 2026-12-22T16:48:12Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:48:35Z tidy-ochre-adder: cold read
- 2026-12-22T16:48:37Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:49:44Z tidy-ochre-adder planning → todo
- 2026-12-22T16:49:47Z tidy-ochre-adder: renumbered from TASK-SXMFMM
