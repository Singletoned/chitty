---
title: Plan loop choices as pure functions, not process tests
status: todo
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

- [ ] Property tests in `tests/test_plan_loop.py`: `test_choose_ticket` (vary lists, including empty, of tickets whose `owner` and `branch` are missing, `None`, `""` or text: the choice is the first with neither, and the skipped ones are exactly the unowned ones on a branch, in order) and `test_waiting_count` (vary records with and without `answers` and `discuss`: every record counts except those with answers and no `discuss`). Each fails when the function it tests returns `None`.
- [ ] The five tests named in the description are gone, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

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
