---
title: Make timeout descendant cleanup test deterministic under parallel pytest
status: done
labels:
  - bug
created: 2026-11-27
---

## Description

`TestDirectAgentTimeout.test_descendant_gets_grace_period_after_agent_exits` (`tests/test_run_timeout.py:107-132`) fails intermittently under parallel `pytest -n auto` with `descendant cleanup was cut short by SIGKILL` (seen during `TASK-653` review).

Root cause: the test calls `_run_agent(..., timeout=1)` on an agent Python process that spawns a child Python process, with no readiness handshake. Under parallel CPU load, starting two nested Python interpreters can take over 1 second, so `timeout=1` calls `terminate_process_tree` before the child installs its `SIGTERM` handler (or before it is spawned), killing it before it writes `marker`.

Change `test_descendant_gets_grace_period_after_agent_exits` in `tests/test_run_timeout.py`:

- Call `chitty.commands.terminate_process_tree(process)` directly (the function `_run_agent` calls on timeout at `src/chitty/run.py:346`; the adjacent test `test_timeout_terminates_agent_and_child_but_preserves_process_group` still covers `_run_agent`'s timeout path).
- In `child_script`, install `signal.signal(signal.SIGTERM, cleanup)` first, then create a readiness file (`ready = self.root / "child-ready"`) using a `with open(...)` block before sleeping. In `cleanup`, sleep `0.5` seconds, write `marker` using a `with open(...)` block, and exit `0`.
- Start the agent process with `subprocess.Popen` redirecting `stderr` to a file (for example `self.root / "agent-stderr.log"`, avoiding pipe-EOF deadlocks if a child inherits streams). Poll `ready.exists()` every `0.02` seconds up to a 10-second deadline, breaking early if `process.poll() is not None`.
- Wrap the wait and termination in `try`/`finally`, calling `terminate_process_tree(process)` in `finally` whenever `process.poll() is None` so a live agent tree is never left running on timeout or exception. If `ready` never appears, fail the test including the contents of the stderr log file. Once `ready` exists, call `terminate_process_tree(process)` and assert `marker.exists()` (`"descendant cleanup was cut short by SIGKILL"`).

No property test: single OS process/signal synchronization test in `tests/test_run_timeout.py` with no pure core.

Out of scope: changing `src/chitty/commands.py` or `src/chitty/run.py`, and other tests in `tests/test_run_timeout.py`.

## Acceptance Criteria

- [x] `test_descendant_gets_grace_period_after_agent_exits` in `tests/test_run_timeout.py` waits for the descendant `ready` file (terminating any live agent tree in `finally` and reporting the stderr log file on failure) before calling `terminate_process_tree(process)`, and passes across 10 consecutive runs
- [x] Slow-startup proof: with a temporary `time.sleep(1.5)` inserted before `signal.signal` in `child_script`, the pre-change test fails (`AssertionError`) and the updated test passes (record both runs in a note, then remove the temporary sleep); `make check` passes

## Plan

Demonstrate the existing test fails with a slow child startup, then synchronize termination on a child readiness file with guaranteed cleanup and stderr diagnostics. Repeat the delayed test and run it ten times without the delay, format, and run make check.

## Notes

Slow-start proof: inserting time.sleep(1.5) before the signal handler made the original focused pytest fail with AssertionError (missing cleanup marker); the updated focused test passed with the same delay. Removed the temporary delay.

Reviewed:
1: pass - The focused pytest passed 10 consecutive runs; inspection confirms readiness polling, stderr diagnostics and finally cleanup. One earlier run failed after 111.73 seconds during severe system load (a standalone ps took 3.35 seconds); the subsequent ten runs and make check passed.
2: pass - In a temporary merge-base worktree, the focused pytest with time.sleep(1.5) before the handler failed with AssertionError: descendant cleanup was cut short by SIGKILL; the updated test with the same delay passed. Temporary worktree removed. make check passed: 1359 tests and 726 subtests.

## Summary

The descendant cleanup test waits for the child signal handler to be ready before terminating the agent tree, with stderr diagnostics and guaranteed cleanup. Slow-start proof recorded; ten focused runs and make check passed.

## History

- 2026-11-27T08:48:58Z mellow-amber-wren → backlog
- 2026-11-27T08:49:00Z mellow-amber-wren: changed notes
- 2026-11-27T12:03:32Z eager-bronze-dormouse backlog → planning
- 2026-11-27T12:05:51Z eager-bronze-dormouse: changed title, labels, description, acceptance criteria
- 2026-11-27T12:05:51Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T12:08:12Z eager-bronze-dormouse: replaced notes; changed description, acceptance criteria
- 2026-11-27T12:08:12Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T12:08:14Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T12:10:03Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T12:10:03Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T12:10:21Z eager-bronze-dormouse planning → todo
- 2026-11-27T12:58:49Z nimble-violet-raven todo → doing
- 2026-11-27T13:22:48Z nimble-violet-raven: wrote the plan
- 2026-11-27T13:23:47Z nimble-violet-raven: changed notes
- 2026-11-27T13:28:25Z nimble-violet-raven: changed summary
- 2026-11-27T13:32:52Z nimble-violet-raven doing → review
- 2026-11-27T13:44:39Z quick-amber-yellowhammer: changed notes; ticked acceptance criteria
- 2026-11-27T13:44:39Z quick-amber-yellowhammer review → done
