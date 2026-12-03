---
title: Plan loop page buttons as pure functions, not server tests
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10284
created: 2026-12-03
moved_from: TASK-JDG5J8
---

## Description

Decided with the person, 2026-12-03: `tests/test_plan_loop.py` (92 s of a 1,497 s suite) keeps only pure tests. Where part of a slow test can be pure, move that logic into a pure function and test it there; delete the rest. "Pure" here means no process, server or Git; a temporary directory is fine. This ticket covers the review page's buttons.

In `scripts/plan_loop.py`, extract from `do_POST` and use:

- `edit_arguments(action, record, owner)`: the `chitty edit` arguments after the ticket ID for `approve`, `drop` and `backlog`, the same as today: `drop` passes the summary as `--summary`, `backlog` puts it after the fixed text in `--note`. Only `approve` uses the ticket's current `owner`: it keeps `untestable` and clears any other.
- `answers_from_form(body, questions)`: for a decoded `str` body, the answers as submitted, untrimmed, in question order, or `None` unless every question has an answer that is not blank after `strip()` and there is at least one question.

Delete `test_approve_and_drop`, `test_approve_keeps_untestable_owner`, `test_back_to_backlog` and `test_answer_and_discuss`, with `start_server`, `write_record`, `post` and their unused imports. Accepted losses: HTTP status codes (including refusing to approve a ticket that is not `to-approve`), deleting the record, and `discuss`.

Out of scope: any change in what the script does.

## Acceptance Criteria

- [x] In `tests/test_plan_loop.py`: `test_edit_arguments` (property; vary the summary, and the owner among `None`, `""`, `untestable` and other text: each action gives its status and `--human`; `drop` has the summary as `--summary`; the `--note` of `backlog` ends with it; `backlog` clears the owner; `approve` keeps only `untestable`) and `test_answers_from_form` (property; vary questions and answers, encoded with `urlencode`: non-blank answers come back unchanged and in order, and any missing, empty or whitespace-only answer, or no questions, gives `None`). Each fails when the function it tests returns an empty list.
- [x] The four tests named in the description are gone, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

## Plan

Extract the existing action argument and answer parsing logic into pure helpers, replace the four server tests with property tests, verify empty-list mutations fail, then format and run checks and focused tests.

## Notes

### 2026-12-03T20:22:23Z golden-white-stoat

Reviewed: Helpers preserve the original button behavior and the requested pure properties cover the specified cases.
1: pass - Both property tests pass; in a temporary merge-base worktree, running each with its helper mutated to return [] failed: test_edit_arguments reported [] != ['-s', 'todo']; test_answers_from_form reported [] != None.
2: pass - The four named server tests and helpers are removed; .venv/bin/pytest -q tests/test_plan_loop.py reports 21 passed.

## Summary

Extracted pure edit-argument and form-answer helpers and replaced four server tests with property tests. Focused tests and make check pass; both properties fail when their helper returns an empty list.

## History

- 2026-12-03T15:28:50Z plan-loop → planning
- 2026-12-03T15:28:56Z plan-loop: changed acceptance criteria
- 2026-12-03T15:29:13Z plan-loop planning → cold-read
- 2026-12-03T15:30:27Z plan-loop: changed description, acceptance criteria
- 2026-12-03T15:30:27Z plan-loop cold-read → planning
- 2026-12-03T15:31:13Z plan-loop planning → cold-read
- 2026-12-03T15:31:17Z plan-loop cold-read → to-approve
- 2026-12-03T15:31:32Z plan-loop: renumbered from TASK-JDG5J8
- 2026-12-03T19:33:22Z human: changed owner
- 2026-12-03T19:33:22Z human to-approve → todo
- 2026-12-03T20:14:09Z zesty-indigo-eel todo → doing
- 2026-12-03T20:16:07Z zesty-indigo-eel: wrote the plan
- 2026-12-03T20:17:18Z zesty-indigo-eel: changed summary
- 2026-12-03T20:18:56Z zesty-indigo-eel doing → review
- 2026-12-03T20:22:23Z golden-white-stoat: changed notes; ticked acceptance criteria
- 2026-12-03T20:22:23Z golden-white-stoat review → done
