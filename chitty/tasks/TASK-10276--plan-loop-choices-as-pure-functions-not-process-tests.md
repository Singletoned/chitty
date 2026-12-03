---
title: Plan loop choices as pure functions, not process tests
status: done
labels:
  - epic:TASK-10152
created: 2026-12-03
moved_from: TASK-YGXE8M
---

## Description

Decided with the person, 2026-12-03: `tests/test_plan_loop.py` (92 s of a 1,497 s suite) keeps only pure tests. Where part of a slow test can be pure, move that logic into a pure function and test it there; delete the rest. "Pure" here means no process, server or Git; a temporary directory is fine. This ticket covers how `run` chooses what to do.

In `scripts/plan_loop.py`, extract and use:

- `needs_resume(record)`: whether a record has a non-empty `answers` and `discuss` is missing or false. Use it in `resume_answered` and the waiting count.
- `waiting_count(records)`: how many records do not need resuming. `run` still reads only files whose stem is in `waiting_ids` and passes those.
- `choose_ticket(tickets)`: a tuple of the first ticket with no owner and no branch (or `None`) and the list of unowned tickets on a branch. `None` and `""` both mean no owner or branch. `run` still prints the skip messages.

Delete `test_waiting_limit`, `test_skips_ticket_whose_newest_copy_is_on_another_branch`, `test_discuss_is_never_resumed`, `test_answered_session_resumes_first` and `test_oldest_answered_and_missing_cwd`. Accepted losses: the checks that `run` stops at the limit, resumes before claiming and takes the oldest record first, fails on a missing `cwd`, and prints skip messages.

Out of scope: any change in what the script does.

## Acceptance Criteria

- [x] Property tests in `tests/test_plan_loop.py`: `test_choose_ticket` (vary lists, including empty, of tickets whose `owner` and `branch` are missing, `None`, `""` or text: the choice is the first with neither, and the skipped ones are exactly the unowned ones on a branch, in order) and `test_waiting_count` (vary records with and without `answers` and `discuss`: every record counts except those with answers and no `discuss`). Each fails when the function it tests returns `None`.
- [x] The five tests named in the description are gone, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

## Plan

Extract the three selection predicates, integrate them without changing file filtering or messages, replace the five specified process tests with property tests, and verify the focused suite and checks.

## Notes

### 2026-12-03T19:35:17Z open-jade-wren

Both new property tests failed as expected when their respective function was replaced with a function returning None; the focused suite passes with the implementation.

### 2026-12-03T19:42:45Z witty-jade-toad

Reviewed: The selection helpers preserve the existing run behavior.
1: pass - Both property tests cover the requested inputs. In a temporary worktree, replacing each helper with `return None` made `pytest -q tests/test_plan_loop.py::test_choose_ticket` fail with TypeError and `pytest -q tests/test_plan_loop.py::test_waiting_count` fail with `None == 0`.
2: pass - The five named tests are removed; `.venv/bin/pytest -q tests/test_plan_loop.py` reports 24 passed and 5 subtests passed. `make check` passes.

## Summary

Extracted and integrated pure resume, waiting-count and ticket-choice functions; replaced the five specified process tests with property tests. make check and the focused plan-loop suite pass.

## History

- 2026-12-03T12:35:11Z plan-loop → planning
- 2026-12-03T12:35:43Z plan-loop planning → cold-read
- 2026-12-03T12:41:12Z plan-loop: changed description
- 2026-12-03T12:41:12Z plan-loop cold-read → planning
- 2026-12-03T12:41:24Z plan-loop: changed acceptance criteria
- 2026-12-03T12:41:30Z plan-loop planning → cold-read
- 2026-12-03T12:42:33Z plan-loop: changed description
- 2026-12-03T12:42:33Z plan-loop cold-read → planning
- 2026-12-03T12:43:13Z plan-loop planning → cold-read
- 2026-12-03T12:43:15Z plan-loop cold-read → to-approve
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-YGXE8M
- 2026-12-03T15:28:46Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T15:28:46Z plan-loop to-approve → planning
- 2026-12-03T15:29:05Z plan-loop planning → cold-read
- 2026-12-03T15:30:24Z plan-loop: changed description, acceptance criteria
- 2026-12-03T15:30:24Z plan-loop cold-read → planning
- 2026-12-03T15:30:57Z plan-loop planning → cold-read
- 2026-12-03T15:31:01Z plan-loop cold-read → to-approve
- 2026-12-03T19:31:32Z human: changed owner
- 2026-12-03T19:31:32Z human to-approve → todo
- 2026-12-03T19:31:46Z open-jade-wren todo → doing
- 2026-12-03T19:33:56Z open-jade-wren: wrote the plan
- 2026-12-03T19:35:17Z open-jade-wren: changed notes, summary; ticked acceptance criteria
- 2026-12-03T19:38:22Z open-jade-wren doing → review
- 2026-12-03T19:42:45Z witty-jade-toad: changed notes
- 2026-12-03T19:42:45Z witty-jade-toad review → done
