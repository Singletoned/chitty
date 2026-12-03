---
title: Plan loop result checks as pure functions, not process tests
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10276
created: 2026-12-03
moved_from: TASK-B2DZBY
---

## Description

Decided with the person, 2026-12-03: `tests/test_plan_loop.py` (92 s of a 1,497 s suite) keeps only pure tests. Where part of a slow test can be pure, move that logic into a pure function and test it there; delete the rest. "Pure" here means no process, server or Git; a temporary directory is fine. This ticket covers checking a session's result.

In `scripts/plan_loop.py`, extract and use these, keeping each message word for word. `worktree` and `record` are `Path`s, `agent` is a list, and `check_resumed_record` takes the ticket ID from `before["id"]`:

- `check_new_record(data, task_id, session, worktree, record)`: raises the two `ValueError`s `run` raises today, for a changed ID, session or directory, and for unexpected answers.
- `check_resumed_record(before, after, record)`: raises the two `resume_answered` raises today, for answers left in, and for a changed ID, session or directory.
- `failure_message(task_id, returncode, clean, worktree, agent, session)`: the line printed when a session fails, with the resume command unless it was clean.

Delete `test_failed_session_with_work_keeps_claim`, `test_failed_session_releases_clean_claim`, `test_agent_missing_or_invalid_record`, `test_agent_invalid_split_off_record` and `test_resumed_session_must_rewrite_record`. Accepted losses: the checks that a failed session's claim, worktree and branch are kept or released, and that `run` reads split-off records.

Add `test_read_record_errors`: `read_record` on a missing file, broken YAML and an invalid record raises an error naming the ticket and path (a small fixed set, so no property).

Out of scope: any change in what the script does.

## Acceptance Criteria

- [x] In `tests/test_plan_loop.py`: property tests `test_check_new_record` and `test_check_resumed_record` (vary which of `id`, `session`, `cwd` and `answers` are wrong: an error naming the ticket and record path exactly when any is wrong), property test `test_failure_message` (vary paths with spaces and quotes: the text after `continue: ` splits with `shlex` back into the `cd` path and resume command, and is absent when clean), and `test_read_record_errors`. The three property tests fail against stubs; `test_read_record_errors` is a regression test.
- [x] The five tests named in the description are gone, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

## Plan

Extract the existing record checks and failure text unchanged into pure helpers; replace the five process tests with property tests for those helpers and fixed read-record error cases, verify the properties against stubs, then run formatting and checks.

## Notes

### 2026-12-03T20:06:17Z able-ginger-puffin

The three new property tests failed against empty helper stubs; the read-record regression passed. The completed helpers preserve the original messages and check precedence.

### 2026-12-03T20:11:24Z plucky-jade-urchin

Reviewed: Extracted checks preserve the original messages and precedence.
1: pass - `.venv/bin/pytest -q tests/test_plan_loop.py` passed, including the read-record regression. In a temporary worktree, replacing the three helpers with `pass` and running their three property tests produced three failures: both record tests did not raise ValueError, and the failure-message test got None.
2: pass - The complete diff removes all five named tests; `.venv/bin/pytest -q tests/test_plan_loop.py` passed (23 tests), and `make check` passed.

## Summary

Extracted pure session result checks and failure messaging, replaced the five specified process tests with property and record-error tests. make check and tests/test_plan_loop.py pass.

## History

- 2026-12-03T15:28:48Z plan-loop → planning
- 2026-12-03T15:29:09Z plan-loop planning → cold-read
- 2026-12-03T15:30:07Z plan-loop: changed description
- 2026-12-03T15:30:07Z plan-loop cold-read → planning
- 2026-12-03T15:31:05Z plan-loop planning → cold-read
- 2026-12-03T15:31:09Z plan-loop cold-read → to-approve
- 2026-12-03T15:31:32Z plan-loop: renumbered from TASK-B2DZBY
- 2026-12-03T19:33:13Z human: changed owner
- 2026-12-03T19:33:13Z human to-approve → todo
- 2026-12-03T20:02:16Z able-ginger-puffin todo → doing
- 2026-12-03T20:04:19Z able-ginger-puffin: wrote the plan
- 2026-12-03T20:06:17Z able-ginger-puffin: changed notes, summary
- 2026-12-03T20:07:50Z able-ginger-puffin doing → review
- 2026-12-03T20:11:24Z plucky-jade-urchin: changed notes; ticked acceptance criteria
- 2026-12-03T20:11:24Z plucky-jade-urchin review → done
