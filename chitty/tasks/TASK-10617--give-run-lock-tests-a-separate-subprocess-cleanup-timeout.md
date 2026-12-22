---
title: Give run-lock tests a separate subprocess cleanup timeout
status: todo
labels:
  - bug
created: 2026-12-22
moved_from: TASK-KSB8PJ
---

## Description

The 2026-12-22 review preflight for `TASK-10594` failed in `tests/test_run_lock.py::test_wait_for_timeout_kills_and_reports_running_process`. That test sets `WAIT_SECONDS` to 0.1 to force the readiness wait to expire. `RunLock.wait_for` also passes `WAIT_SECONDS` to `Popen.communicate()` after killing the child, so under load cleanup raises `subprocess.TimeoutExpired` instead of the intended `AssertionError` with the child's diagnostics. See `.worktrees/task-10594/.chitty/check.log` (2340 other tests passed). This helper is already on `main` and is not part of the signal-handling change.

Give subprocess cleanup its own bounded timeout, independent of the readiness deadline. Keep the readiness timeout test short and keep reporting the child's exit code, stdout and stderr.

## Acceptance Criteria

- [ ] Add deterministic regression coverage to the readiness-timeout test: when `WAIT_SECONDS` is reduced to force expiry, verify that subprocess cleanup receives a separate timeout budget. The regression must fail with the shared budget without relying on a slow machine or a sleep to delay cleanup; retain the assertions that the child is reaped and the timeout diagnostics are reported.

## History

- 2026-12-22T10:41:06Z vivid-hazel-yellowhammer → todo
- 2026-12-22T10:41:09Z vivid-hazel-yellowhammer: renumbered from TASK-KSB8PJ
