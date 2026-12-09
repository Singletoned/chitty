---
title: 'Plan loop: skip resuming records of tickets not waiting'
status: done
created: 2026-12-07
moved_from: TASK-YJXBST
---

## Description

`resume_answered` in `src/chitty/planning.py` resumes every record with `answers`, `feedback` or a legacy `summary`, whatever the ticket's status. After the old `var/plan-loop/` records moved, 4 of 15 belonged to tickets already `done`, `backlog` or `todo`. Each would cost a full planning session in a stale worktree to rewrite a summary nobody sees. `chitty serve` and the waiting limit already ignore such records (`WAITING_STATUSES`).

Change `src/chitty/planning.py`:

- `resume_answered(directory, template, env, waiting_ids)` skips, silently, any record whose file stem is not in `waiting_ids`. Leave the record file in place.
- `run_plan` runs its existing `chitty list -s planning -s to-approve --json` before `resume_answered`, and passes the IDs to both `resume_answered` and the waiting count.
- Update the `--mode plan` bullet in `docs/plan/next-action-and-runner.md`: it resumes only records whose ticket is `planning` or `to-approve`.

Existing tests to update: `tests/test_planning.py::test_resume_propagates_other_restoration_errors` passes `{"TASK-1"}` as `waiting_ids`. `tests/test_planning.py::test_run_plan_skips_missing_legacy_worktree` writes records for `TASK-1` and `TASK-2` with no tickets; add both tickets to the repository in `planning` first.

Out of scope: deleting stale records, `chitty join`, and interrupted sessions with no record (`TASK-10419`).

No property test: the change is one set-membership check in a function that runs an external agent; a fixed case covers it.

Regression tests: `tests/test_planning.py::test_run_plan_starts_and_resumes`, `tests/test_planning.py::test_run_plan_skips_missing_legacy_worktree`, `tests/test_planning.py::test_resume_propagates_other_restoration_errors`.

## Acceptance Criteria

- [x] `tests/test_planning.py::test_run_plan_skips_records_of_tickets_not_waiting`, parametrised over `planning` and `to-approve`, passes: ticket `TASK-1` in `done` and `TASK-2` in the given status each have a record with `feedback` and an existing `cwd`, `TASK-1`'s older. One `chitty run --mode plan` runs the resume command once, for `TASK-2`; `TASK-1`'s record is unchanged. A second run exits 3 with no `to-plan` tickets and starts no agent.

## Plan

Add an integration regression for stale and waiting records, verify it fails, then filter resumes by the existing waiting-ticket IDs, update existing tests and documentation, and run checks.

## Notes

### 2026-12-09T11:00:41Z eager-indigo-yellowhammer

Regression test failed before the fix for both waiting statuses: the stale TASK-1 session ran instead of TASK-2.

### 2026-12-09T11:09:45Z plucky-umber-toad

Reviewed: Planning resumes only waiting tickets; stale records remain untouched.
1: pass - `.venv/bin/pytest -q tests/test_planning.py` passed 70 tests, including both statuses and the listed regression tests. In a detached HEAD worktree with pre-fix `src/chitty/planning.py`, `.venv/bin/pytest -q tests/test_planning.py::test_run_plan_skips_records_of_tickets_not_waiting` failed for both statuses: TASK-1 resumed instead of TASK-2. `make check` passed.

## Summary

Planning resumes only records for tickets in planning or to-approve, leaving stale records untouched. Added parametrised integration coverage and updated the planning guide. Verified tests/test_planning.py and make check.

## History

- 2026-12-07T21:40:14Z kind-ochre-toad → backlog
- 2026-12-07T21:40:15Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-YJXBST
- 2026-12-07T22:20:48Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:48:41Z plan-loop: changed owner
- 2026-12-07T23:48:41Z plan-loop to-plan → planning
- 2026-12-07T23:49:34Z plan-loop: changed title, description, acceptance criteria
- 2026-12-07T23:49:47Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-07T23:49:54Z plan-loop: changed acceptance criteria
- 2026-12-07T23:50:02Z plan-loop planning → cold-read
- 2026-12-07T23:50:27Z plan-loop: cold read
- 2026-12-07T23:50:31Z plan-loop cold-read → planning
- 2026-12-07T23:50:40Z plan-loop: changed acceptance criteria
- 2026-12-07T23:50:40Z plan-loop planning → to-approve
- 2026-12-09T10:03:38Z human: changed owner
- 2026-12-09T10:03:38Z human to-approve → todo
- 2026-12-09T10:56:34Z eager-indigo-yellowhammer todo → doing
- 2026-12-09T10:58:57Z eager-indigo-yellowhammer: ran work with agent_command
- 2026-12-09T10:59:09Z eager-indigo-yellowhammer: wrote the plan
- 2026-12-09T11:00:41Z eager-indigo-yellowhammer: changed notes, summary
- 2026-12-09T11:04:59Z eager-indigo-yellowhammer: changed owner
- 2026-12-09T11:04:59Z eager-indigo-yellowhammer doing → review
- 2026-12-09T11:08:26Z plucky-umber-toad: ran review with agent_command
- 2026-12-09T11:09:45Z plucky-umber-toad: changed notes; ticked acceptance criteria
- 2026-12-09T11:09:45Z plucky-umber-toad review → done
