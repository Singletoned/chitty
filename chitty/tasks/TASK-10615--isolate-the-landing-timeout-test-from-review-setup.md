---
title: Isolate the landing timeout test from review setup
status: done
labels:
  - bug
created: 2026-12-22
moved_from: TASK-HWR35R
---

## Description

`tests/test_review_merge.py::test_landing_check_timeout_records_error_without_advancing_main` failed in the review preflight for `TASK-10594` on 2026-12-22. The test expected `done → error` during landing, but observed `review → error`. The retained pytest fixture's ticket worktree `.chitty/check.log` starts with `# chitty setup:` and ends with `# timed out after 1 seconds`; the landing command was never reached. The test sets the global `command_timeout = 1`, which also applies to the fixture's Python setup command.

Keep the real landing timeout coverage, but isolate its short timeout from review setup and other earlier phases. Do not change production timeout semantics or add retries.

## Acceptance Criteria

- [x] The landing-timeout regression remains a real end-to-end timeout test: it reaches landing, records `Runner error (landing)` and the landing command's timeout, and leaves `main` and the ticket worktree unchanged. Demonstrate that the fixture still reaches the landing timeout with setup deliberately taking longer than one second.

## Plan

Make the fixture setup deliberately sleep over one second; keep the normal timeout for earlier phases and override only the landing check timeout in the in-process test, while preserving the real subprocess timeout and landing assertions. First demonstrate the existing global timeout fails with slow setup.

## Notes

### 2026-12-22T05:26:09Z honest-maroon-badger

With setup sleeping two seconds and the original global one-second timeout, the focused test failed: review → error instead of done → error. With only the landing timeout overridden, the focused test passed. make check passed; make test was terminated after 20 minutes at 27%, with no failure reported.

### 2026-12-22T09:18:10Z calm-hazel-badger

Reviewed: The isolated landing timeout retains the real subprocess and keeps the slower setup outside the short timeout.
1: pass - `.venv/bin/pytest -q tests/test_review_merge.py::test_landing_check_timeout_records_error_without_advancing_main` passed with two-second setup, landing timeout and retained clean worktree assertions; `make check` passed. The criterion specifies regression coverage.

## Summary

Isolated the real landing subprocess timeout from setup by overriding only the landing-check timeout in the test. Slow setup now reproduces the former failure; the fixed test verifies landing output, timeout, unchanged main and a clean retained worktree. Focused test and make check pass; make test timed out after 20 minutes at 27% without reporting a failure.

## History

- 2026-12-22T02:23:13Z lively-teal-urchin → todo
- 2026-12-22T02:23:15Z lively-teal-urchin: renumbered from TASK-HWR35R
- 2026-12-22T04:14:13Z honest-maroon-badger todo → doing
- 2026-12-22T04:26:13Z honest-maroon-badger: ran work with agent_command
- 2026-12-22T04:26:56Z honest-maroon-badger: wrote the plan
- 2026-12-22T05:26:09Z honest-maroon-badger: changed notes
- 2026-12-22T05:26:16Z honest-maroon-badger: changed summary
- 2026-12-22T09:11:21Z honest-maroon-badger: changed owner
- 2026-12-22T09:11:21Z honest-maroon-badger doing → review
- 2026-12-22T09:17:24Z calm-hazel-badger: ran review with agent_command
- 2026-12-22T09:18:10Z calm-hazel-badger: changed notes; ticked acceptance criteria
- 2026-12-22T09:18:10Z calm-hazel-badger review → done
