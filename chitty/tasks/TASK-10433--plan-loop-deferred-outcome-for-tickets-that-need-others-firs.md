---
title: 'Plan loop: `deferred` outcome for tickets that need others first'
status: done
depends_on:
  - TASK-10454
created: 2026-12-07
moved_from: TASK-YT2WPE
---

## Description

A planner can find, part-way through a session, that its ticket cannot be planned until other tickets finish, because a decision needs their output. `OUTCOMES` in `src/chitty/planning.py` holds only `ready`, `questions` and `drop`, and each hands the ticket to the person. So the planner guesses, asks questions only the missing work can answer, or picks `drop`.

Add a `deferred` outcome. The planner sets `depends_on`, leaves the ticket in `to-plan` with no owner, lands the plan branch, and writes a record with `outcome: deferred`. The plan loop skips `to-plan` tickets that `dependency_reason` (in `src/chitty/store.py`) reports on (`TASK-10454`), so the ticket returns to planning by itself once its dependencies finish. The loop checks the ticket, then deletes the record, because nothing waits for the person.

Changes:

- `src/chitty/planning.py`: add `deferred` to `OUTCOMES` and to the `validate_record` error message. Add a pure function that takes the record path, the ticket's status and owner, and its `dependency_reason`. It raises `ValueError` naming the record and the problem unless the ticket is `to-plan`, has no owner, and has a `dependency_reason` (an unfinished or broken dependency: either one keeps the loop off the ticket). Wherever the loop accepts a finished record (`run_plan` after `check_new_record`, `resume_answered` after `check_resumed_record`, and `resume_interrupted` after `check_new_record`), if the outcome is `deferred`: read the ticket from the main checkout, run the check, then delete the record. On failure the error stops the run and the record stays.
- `src/chitty/page.py`: a kept record whose ticket is `planning` or `to-approve` is shown, so add `deferred` to `OUTCOME_BADGES` (label "Deferred") and to the header counts and filters.
- `src/chitty/plan_prompt.md`: under `Outcomes:`, add "- `deferred`: the ticket cannot be planned until other tickets finish: set `depends_on` and move it to `to-plan` with no owner {land}." Change the `drop` line to say `drop` means the ticket should not be built. Change "one YAML record per ticket left for the person in `to-approve` or `planning`" to also cover this ticket when its outcome is `deferred`.

Out of scope: refusing `drop` unless the ticket is `dropped` (`drop` leaves the decision to the person), and checking ticket status for the other outcomes.

No property test: the check covers a small fixed set of cases, each listed in the criteria.

Regression tests: `tests/test_planning.py::test_run_plan_starts_and_resumes`, `tests/test_planning.py::test_run_plan_resumes_interrupted_session`, `tests/test_planning.py::test_page_shows_every_record`.

## Acceptance Criteria

- [x] `tests/test_planning.py::test_run_plan_deferred_outcome`, parametrised over the start, answered-resume and interrupted-resume paths, passes. `TASK-2` is `todo`. The fake agent sets `TASK-1` to `to-plan` with no owner and `depends_on: TASK-2` in the main checkout (as landing would), then writes a valid record with `outcome: deferred`. That `chitty run --mode plan` exits 0 and the record file no longer exists. The next run exits 3 and starts no agent. After `TASK-2` is set to `done`, the next run starts an agent for `TASK-1`.
- [x] `tests/test_planning.py::test_run_plan_deferred_outcome_refuses_wrong_ticket`, parametrised over the same three paths and over three wrong tickets (left in `planning`, owner still set, every dependency `done`), passes. `chitty run --mode plan` exits non-zero, stderr names the record path and the problem, and the record file still exists.
- [x] `tests/test_planning.py::test_page_shows_deferred_record` passes: `chitty serve` shows a `planning` ticket whose record has `outcome: deferred` with a "Deferred" badge, and the header has a Deferred filter with count 1.
- [x] `tests/test_planning.py::test_check_deferred_ticket` passes as a Hypothesis property over status, owner (none or any text) and dependency reason (none, unfinished or broken text): the check accepts exactly `to-plan` with no owner and a reason, and otherwise raises `ValueError` naming the record.

## Plan

Validate deferred records against the main checkout on all three completion paths before deleting them; add the outcome to the planning prompt and page, with property and integration coverage for valid and invalid tickets.

## Notes

### 2026-12-09T23:58:20Z youthful-jade-raven

Decided: conflicting property-test guidance -> follow criterion 4 and add the Hypothesis property, because the explicit acceptance criterion specifies it. All 14 deferred cases failed against the original implementation and pass with the change.

### 2026-12-10T01:51:12Z rosy-yellow-badger

Reviewed: Deferred outcomes meet the criteria. `make check` passed; the full pytest suite reported 1876 passed and 759 subtests passed with four workers. The original `make test` run timed out without reporting its failure details.
1: pass - `test_run_plan_deferred_outcome` passes for all three paths; on the base implementation all three failed with an invalid outcome.
2: pass - `test_run_plan_deferred_outcome_refuses_wrong_ticket` passes all nine combinations; all nine fail on the base implementation.
3: pass - `test_page_shows_deferred_record` passes; on the base implementation it fails because the Deferred badge is absent.
4: pass - `test_check_deferred_ticket` passes; on the base implementation it fails because the check does not exist.
The three named regression tests pass. Base verification applied the test diff to a detached merge-base checkout and ran `.venv/bin/pytest -q tests/test_planning.py -k 'test_run_plan_deferred_outcome or test_page_shows_deferred_record or test_check_deferred_ticket'`: 14 failed on base; all 14 pass on the branch.

## Summary

Added deferred planning outcomes with main-checkout validation and record cleanup on start and both resume paths, plus page filters and prompt guidance. Verified deferred cases, make check and make test.

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:19Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-YT2WPE
- 2026-12-07T22:20:54Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:52:05Z plan-loop: changed owner
- 2026-12-07T23:52:05Z plan-loop to-plan → planning
- 2026-12-07T23:53:29Z plan-loop: changed title, description, acceptance criteria
- 2026-12-07T23:53:41Z plan-loop: replaced notes
- 2026-12-07T23:53:51Z plan-loop: changed acceptance criteria
- 2026-12-07T23:53:59Z plan-loop: changed acceptance criteria
- 2026-12-07T23:54:08Z plan-loop planning → cold-read
- 2026-12-07T23:54:48Z plan-loop: cold read
- 2026-12-07T23:54:50Z plan-loop cold-read → planning
- 2026-12-07T23:55:08Z plan-loop: changed description
- 2026-12-07T23:55:10Z plan-loop: changed acceptance criteria
- 2026-12-07T23:55:16Z plan-loop planning → cold-read
- 2026-12-07T23:55:38Z plan-loop: cold read
- 2026-12-07T23:55:40Z plan-loop cold-read → planning
- 2026-12-07T23:55:52Z plan-loop: changed description
- 2026-12-07T23:55:56Z plan-loop: changed acceptance criteria
- 2026-12-07T23:56:06Z plan-loop planning → to-approve
- 2026-12-09T22:49:36Z plan-loop: changed title, dependencies, description
- 2026-12-09T22:49:36Z plan-loop to-approve → planning
- 2026-12-09T22:49:39Z plan-loop: changed acceptance criteria
- 2026-12-09T22:49:48Z plan-loop planning → cold-read
- 2026-12-09T22:50:10Z plan-loop: cold read
- 2026-12-09T22:50:13Z plan-loop cold-read → planning
- 2026-12-09T22:50:43Z plan-loop: changed description
- 2026-12-09T22:50:47Z plan-loop: changed acceptance criteria
- 2026-12-09T22:50:55Z plan-loop planning → cold-read
- 2026-12-09T22:51:22Z plan-loop: cold read
- 2026-12-09T22:51:26Z plan-loop cold-read → planning
- 2026-12-09T22:51:46Z plan-loop: changed description
- 2026-12-09T22:51:50Z plan-loop: changed acceptance criteria
- 2026-12-09T22:52:03Z plan-loop planning → to-approve
- 2026-12-09T22:56:33Z human: changed owner
- 2026-12-09T22:56:33Z human to-approve → todo
- 2026-12-09T23:48:08Z youthful-jade-raven todo → doing
- 2026-12-09T23:50:12Z youthful-jade-raven: ran work with agent_command
- 2026-12-09T23:50:34Z youthful-jade-raven: wrote the plan
- 2026-12-09T23:58:20Z youthful-jade-raven: changed notes, summary
- 2026-12-10T00:00:20Z youthful-jade-raven: changed owner
- 2026-12-10T00:00:20Z youthful-jade-raven doing → review
- 2026-12-10T00:03:28Z rosy-yellow-badger: ran review with agent_command
- 2026-12-10T01:51:12Z rosy-yellow-badger: changed notes; ticked acceptance criteria
- 2026-12-10T01:51:12Z rosy-yellow-badger review → done
