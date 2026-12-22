---
title: Isolate the landing timeout test from review setup
status: todo
labels:
  - bug
created: 2026-12-22
moved_from: TASK-HWR35R
---

## Description

`tests/test_review_merge.py::test_landing_check_timeout_records_error_without_advancing_main` failed in the review preflight for `TASK-10594` on 2026-12-22. The test expected `done → error` during landing, but observed `review → error`. The retained pytest fixture's ticket worktree `.chitty/check.log` starts with `# chitty setup:` and ends with `# timed out after 1 seconds`; the landing command was never reached. The test sets the global `command_timeout = 1`, which also applies to the fixture's Python setup command.

Keep the real landing timeout coverage, but isolate its short timeout from review setup and other earlier phases. Do not change production timeout semantics or add retries.

## Acceptance Criteria

- [ ] The landing-timeout regression remains a real end-to-end timeout test: it reaches landing, records `Runner error (landing)` and the landing command's timeout, and leaves `main` and the ticket worktree unchanged. Demonstrate that the fixture still reaches the landing timeout with setup deliberately taking longer than one second.

## History

- 2026-12-22T02:23:13Z lively-teal-urchin → todo
- 2026-12-22T02:23:15Z lively-teal-urchin: renumbered from TASK-HWR35R
