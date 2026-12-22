---
title: Give run-lock tests a separate subprocess cleanup timeout
status: done
labels:
  - bug
created: 2026-12-22
moved_from: TASK-KSB8PJ
---

## Description

The 2026-12-22 review preflight for `TASK-10594` failed in `tests/test_run_lock.py::test_wait_for_timeout_kills_and_reports_running_process`. That test sets `WAIT_SECONDS` to 0.1 to force the readiness wait to expire. `RunLock.wait_for` also passes `WAIT_SECONDS` to `Popen.communicate()` after killing the child, so under load cleanup raises `subprocess.TimeoutExpired` instead of the intended `AssertionError` with the child's diagnostics. See `.worktrees/task-10594/.chitty/check.log` (2340 other tests passed). This helper is already on `main` and is not part of the signal-handling change.

Give subprocess cleanup its own bounded timeout, independent of the readiness deadline. Keep the readiness timeout test short and keep reporting the child's exit code, stdout and stderr.

## Acceptance Criteria

- [x] Add deterministic regression coverage to the readiness-timeout test: when `WAIT_SECONDS` is reduced to force expiry, verify that subprocess cleanup receives a separate timeout budget. The regression must fail with the shared budget without relying on a slow machine or a sleep to delay cleanup; retain the assertions that the child is reaped and the timeout diagnostics are reported.

## Plan

Extend the existing timeout test to spy on the real child cleanup and assert its timeout budget is independent of the shortened readiness wait; verify it fails first. Introduce a separate bounded cleanup constant, then run the focused test and project checks.

## Notes

### 2026-12-22T13:36:47Z mellow-pearl-lapwing

Decided: cleanup timeout -> 60 seconds independently of readiness, matching the existing normal timeout while keeping cleanup bounded.

### 2026-12-22T13:44:35Z golden-navy-quail

Reviewed: Separate bounded cleanup timeout preserves readiness diagnostics.
1: pass - `make check` and `.venv/bin/python -m pytest tests/test_run_lock.py -q` passed (10 tests). In a detached HEAD worktree, restoring the shared `WAIT_SECONDS` cleanup budget made the focused test fail with `assert 0.1 > 0.1`; the worktree was removed afterward.

## Summary

Separated the subprocess cleanup budget from readiness waiting. The regression failed before the fix (cleanup received 0.1 seconds) and passed afterward; all 10 run-lock tests and make check passed.

## History

- 2026-12-22T10:41:06Z vivid-hazel-yellowhammer → todo
- 2026-12-22T10:41:09Z vivid-hazel-yellowhammer: renumbered from TASK-KSB8PJ
- 2026-12-22T13:27:01Z mellow-pearl-lapwing todo → doing
- 2026-12-22T13:31:43Z mellow-pearl-lapwing: ran work with agent_command
- 2026-12-22T13:32:02Z mellow-pearl-lapwing: wrote the plan
- 2026-12-22T13:36:47Z mellow-pearl-lapwing: changed owner, notes, summary; ticked acceptance criteria
- 2026-12-22T13:36:47Z mellow-pearl-lapwing doing → review
- 2026-12-22T13:43:17Z golden-navy-quail: ran review with agent_command
- 2026-12-22T13:44:35Z golden-navy-quail: changed notes
- 2026-12-22T13:44:35Z golden-navy-quail review → done
