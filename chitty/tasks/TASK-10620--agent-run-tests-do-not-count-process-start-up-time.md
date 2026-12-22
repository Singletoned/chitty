---
title: 'Agent run tests: do not count process start-up time'
status: done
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

- [x] `tests/test_run_timeout.py::test_agent_changing_worktree_is_not_idle` passes when the agent script first sleeps for three seconds, and the old version fails with the same sleep. It fails if the agent stops changing the file for over two seconds after its first change.
- [x] `tests/test_run_agent_output.py::test_descendant_does_not_hold_call_open` asserts that the child is running when `_run_agent` returns, and rejects `waits_for_descendant`. It passes when the agent script first sleeps for three seconds, and the old version fails with the same sleep.
- [x] The added sleeps and pauses are temporary changes to prove the fix, and are not committed.

## Plan

Freeze the runner clock until the first worktree change, then use real elapsed time. Replace the descendant deadline assertion with a release-file handshake and bounded wrong-implementation check. Prove delayed startup and idle-pause behavior with temporary mutations, then run checks.

## Notes

### 2026-12-22T18:15:01Z kind-quartz-badger

Verified both original tests fail with a temporary three-second startup sleep; both updated tests pass with that sleep. A temporary three-second pause after activity makes the idle test fail with stderr idle. The descendant test rejects its bounded waiting implementation.

### 2026-12-22T18:18:14Z kind-quartz-badger

The first review transition was interrupted by the command timeout during its configured checks; rerunning the transition with enough time.

### 2026-12-22T18:29:43Z youthful-silver-heron

Reviewed: Checked the complete diff and ran make check.
1: pass - In a detached worktree, the targeted pytest passed with a three-second startup sleep; the original test failed with stderr idle under the same sleep. A three-second pause after activity made the new test fail with stderr idle.
2: pass - The targeted pytest passed with a three-second startup sleep, including its bounded waits_for_descendant rejection; the original test failed its three-second elapsed assertion with the same startup sleep.
3: pass - The complete diff contains no added startup sleeps or activity pauses; the mutations were confined to a removed detached worktree.

## Summary

Removed startup timing from the two agent tests using a frozen-until-activity clock and a descendant release handshake. Verified delayed startup, idle detection, and the wrong descendant implementation; make check and make test pass.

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
- 2026-12-22T17:43:53Z kind-quartz-badger todo → doing
- 2026-12-22T17:54:01Z kind-quartz-badger: ran work with agent_command
- 2026-12-22T17:54:18Z kind-quartz-badger: wrote the plan
- 2026-12-22T18:15:01Z kind-quartz-badger: changed notes, summary
- 2026-12-22T18:18:14Z kind-quartz-badger: changed notes
- 2026-12-22T18:21:16Z kind-quartz-badger: changed owner
- 2026-12-22T18:21:16Z kind-quartz-badger doing → review
- 2026-12-22T18:27:53Z youthful-silver-heron: ran review with agent_command
- 2026-12-22T18:29:43Z youthful-silver-heron: changed notes; ticked acceptance criteria
- 2026-12-22T18:29:43Z youthful-silver-heron review → done
