---
title: 'Short test timeouts: limit only the command meant to time out'
status: todo
labels:
  - request:REQ-1
  - bug
priority: high
created: 2026-12-22
moved_from: TASK-TDG7QH
---

## Description

Three tests set `command_timeout = 1` in the test project's `chitty.toml` to make one command time out. The limit also applies to commands that run earlier in the test and are meant to succeed. On a busy machine an earlier command takes over a second, and the test fails before it reaches the timeout it is about.

- `tests/test_review_worktree.py::test_refuses_on_check[timeout]`: the check that runs when the ticket moves to `review` timed out on 2026-12-22. This blocks `TASK-10572`.
- `tests/test_command_timeout.py::test_todo_check_timeout_files_fix` and `::test_doing_check_timeout_continues`: `setup` runs before the check. Both fail when `setup` is changed to `sleep 2`.

Change the tests so that the short limit applies only to the command meant to time out. That command must still really run and be stopped by the real timeout code. `TASK-10615` did this for the landing check in `tests/test_review_merge.py`.

Do not lengthen the limit, retry, or change production code: those hide the fault.

Out of scope: `test_format_command_cannot_start_or_times_out` and `test_timeout` in `tests/test_review_check.py`, and `test_todo_setup_timeout`. In those the command meant to time out is the first to run.

No property test: this is a small fixed set of tests.

## Acceptance Criteria

- [ ] `tests/test_review_worktree.py::test_refuses_on_check[timeout]` makes the check that runs on the move to `review` take two seconds, and passes. With that delay and the old limit it fails.
- [ ] `tests/test_command_timeout.py::test_todo_check_timeout_files_fix` and `tests/test_command_timeout.py::test_doing_check_timeout_continues` use a `setup` that takes two seconds, and pass. With that delay and the old limit they fail.

## History

- 2026-12-22T10:08:29Z tidy-ochre-adder → to-plan
- 2026-12-22T10:10:49Z tidy-ochre-adder: replaced notes; changed title, labels, priority, description, acceptance criteria
- 2026-12-22T10:11:32Z tidy-ochre-adder to-plan → planning
- 2026-12-22T10:11:46Z tidy-ochre-adder planning → cold-read
- 2026-12-22T10:12:18Z tidy-ochre-adder: cold read
- 2026-12-22T10:12:29Z tidy-ochre-adder cold-read → planning
- 2026-12-22T10:14:01Z tidy-ochre-adder planning → todo
- 2026-12-22T10:14:05Z tidy-ochre-adder: renumbered from TASK-TDG7QH
