---
title: 'Run-lock tests: show agent output on timeout'
status: done
created: 2026-12-07
moved_from: TASK-PEHZBF
---

## Description

Landing `TASK-10383` on Linux failed when `tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets` timed out after `WAIT_SECONDS` (60) waiting for both reviewers' `.started` files; the full suite then passed locally. The failure said only `timed out waiting for (...)`. `RunLock.wait_for` raises before the test reads the reviewers' output, and the `finally` that collects it then hides it, so the cause cannot be seen.

Make the next failure diagnosable rather than guessing the cause: `RunLock.wait_for` in `tests/test_run_lock.py` takes the running `subprocess.Popen` objects as an optional keyword argument `processes`. It polls them with `Popen.poll()` only (reading the pipes while they run can deadlock). On timeout, or as soon as any of them has exited (with any code: the reviewers wait for `go`, so an early exit is a real problem), it kills the ones still running, collects output with `communicate(timeout=...)`, and fails with an `AssertionError` that holds each process's exit code, stdout and stderr. `communicate()` caches its result, so the test's `finally` still works. `test_concurrent_reviewers_take_different_tickets` passes its reviewers. Once a failure shows the cause, a new ticket fixes it.

Out of scope: changing `WAIT_SECONDS`; the cause of the timeout.

## Acceptance Criteria

- [x] New test `tests/test_run_lock.py::test_wait_for_reports_exited_process`: `wait_for` on a path that never appears, with `processes=` holding one process that prints `boom` to stderr and exits 1, fails within 10 seconds with an `AssertionError` whose message contains `boom` and the exit code. Fails today (`wait_for` takes no `processes`). No property: one fixed failure path.
- [x] Regression tests: `tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets`.

## Plan

Add a failing early-exit test, then make wait_for poll supplied processes and report collected output on early exit or timeout; pass reviewers and run focused and project checks.

## Notes

### 2026-12-07T21:40:19Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-08T01:47:19Z lively-indigo-vole

The new early-exit test failed before the fix with TypeError: unexpected keyword argument processes; it passes after the fix.

### 2026-12-08T01:58:17Z brisk-russet-eel

Reviewed: The diagnostics and reviewer integration meet the ticket requirements; make check passed.
1: pass - pytest tests/test_run_lock.py::test_wait_for_reports_exited_process passes; on the merge base with the new test, it fails with TypeError: unexpected keyword argument 'processes'.
2: pass - pytest tests/test_run_lock.py -q passed all 10 tests, including the concurrent reviewers regression and timeout coverage.

## Summary

Run-lock waits now report process exit codes and output on early exit or timeout, killing remaining processes first. Added early-exit and timeout coverage; the concurrent reviewers regression passes. Verified make check and all tests in tests/test_run_lock.py.

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:19Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PEHZBF
- 2026-12-07T22:42:51Z kind-ochre-toad backlog → planning
- 2026-12-07T22:42:54Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:42:57Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:43:32Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:43:35Z kind-ochre-toad: changed description
- 2026-12-07T22:43:38Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:43:41Z kind-ochre-toad planning → todo
- 2026-12-08T01:33:20Z lively-indigo-vole todo → doing
- 2026-12-08T01:46:11Z lively-indigo-vole: wrote the plan
- 2026-12-08T01:47:19Z lively-indigo-vole: changed notes, summary
- 2026-12-08T01:52:50Z lively-indigo-vole: changed owner
- 2026-12-08T01:52:50Z lively-indigo-vole doing → review
- 2026-12-08T01:58:17Z brisk-russet-eel: changed notes; ticked acceptance criteria
- 2026-12-08T01:58:17Z brisk-russet-eel review → done
