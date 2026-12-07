---
title: 'Plan loop: `backlog` outcome for tickets waiting on others'
status: to-approve
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-YT2WPE
---

## Description

A planned ticket that cannot go further until other tickets finish has no correct planning outcome. `OUTCOMES` in `src/chitty/planning.py` holds only `ready`, `questions` and `drop`. So the planner picks the wrong one. For example, `TASK-593` once got `outcome: drop` with a summary that began "This ticket is not dropped". The person could drop a live ticket from the review page by mistake. The ticket also keeps its `plan-loop` claim in `planning` for days.

Add a `backlog` outcome. The planner sets `depends_on`, moves the ticket to `backlog` with no owner, lands the plan branch, and writes a record with `outcome: backlog`. The loop checks the ticket, then deletes the record: nothing waits for the person, and a stale record would reappear on the review page if the ticket were planned again.

Changes:

- `src/chitty/planning.py`: add `backlog` to `OUTCOMES` and to the `validate_record` error message. After `check_new_record` in `run_plan`, if the outcome is `backlog`, read the ticket from the main checkout. Raise `ChittyError` naming the record and the ticket's status, owner and `depends_on` unless it is `backlog`, has no owner and has at least one dependency; leave the record in place in that case. Otherwise delete the record. Do the same in `resume_answered` after `check_resumed_record`, since a resumed session may also end with `backlog`. Put the ticket check in a pure function so both paths share it.
- `src/chitty/plan_prompt.md`: under `Outcomes:`, add "- `backlog`: the ticket is planned as far as it can go but waits on other tickets: set `depends_on`, move it to `backlog` with no owner {land}." Change the `drop` line to say that `drop` means the ticket should not be built. Change "one YAML record per ticket left for the person in `to-approve` or `planning`" so it also covers this ticket when its outcome is `backlog`.

Out of scope:

- Moving a `backlog` ticket back to `to-plan` automatically when its dependencies finish. The person still does this.
- Refusing `drop` unless the ticket is `dropped`. `drop` leaves the ticket in `planning` so the person decides on the review page.
- Checking the ticket status for the other outcomes, and stale records left by other outcomes.

No property test: the new check covers a small fixed set of cases (status, owner, dependencies), and every case is listed in the criteria.

Regression tests: `tests/test_planning.py::test_run_plan_starts_and_resumes`, `tests/test_planning.py::test_missing_or_invalid_record_fails_loudly`, `tests/test_planning.py::test_page_hides_tickets_not_waiting`.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_run_plan_backlog_outcome` passes: ticket `TASK-1` is `to-plan`, and `TASK-2` is `todo`. The fake start agent sets `TASK-1` to `backlog` with no owner and `depends_on: TASK-2` in the main checkout (as landing would), then writes a valid record with `outcome: backlog`. `chitty run --mode plan` exits 0 and the record file no longer exists. A second run exits 3 and starts no agent.
- [ ] `tests/test_planning.py::test_run_plan_backlog_outcome_refuses_wrong_ticket`, with one case each for the ticket left in `planning`, an owner still set, and no `depends_on`, passes. `chitty run --mode plan` exits non-zero, stderr names the record path and the problem, and the record file still exists.
- [ ] `tests/test_planning.py::test_run_plan_resumed_backlog_outcome` passes: `TASK-1` is `planning` with a record holding `answers`. The fake resume agent sets `TASK-1` to `backlog` with no owner and `depends_on: TASK-2` in the main checkout, and rewrites the record without `answers` and with `outcome: backlog`. `chitty run --mode plan` exits 0 and the record file no longer exists.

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
