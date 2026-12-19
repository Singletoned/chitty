---
title: 'Plan loop: claim tickets by status, not owner'
status: todo
labels:
  - bug
priority: high
created: 2026-12-12
moved_from: TASK-DPQMMK
---

## Description

The plan loop (`src/chitty/planning.py`) sets `--owner plan-loop` when it moves a `to-plan` ticket to `planning`, and only clears it when planning fails. A ticket planned successfully keeps the owner through `to-approve` and into `todo`, so `chitty run` skips it as owned. On 2026-12-12 this left all 11 `todo` tickets unworkable.

The owner is not needed: moving the ticket to `planning` already takes it out of the `to-plan` list that the loop chooses from, so the status is the claim. The loop's `<ID>.session` file already tells its own sessions apart from a person planning by hand.

Change the plan loop so it never sets or clears an owner:

- The claim in `run_plan` (the `chitty edit <ID> -s planning --owner plan-loop` call) sets only the status. The blocked and clean-failure paths stop passing `--owner ""`.
- `interrupted_ids` selects tickets that are `planning` or `cold-read`, have a `<ID>.session` file in the plan directory and have no `<ID>.yaml` record, ignoring owner. A `planning` ticket with no session file is someone planning by hand: the loop leaves it alone and no longer prints "no saved session; release it by hand" for it.
- So that an old session file cannot make a later hand-planned ticket look interrupted, the loop deletes `<ID>.session` once it has read a valid record for the ticket (in `run_plan` and `resume_interrupted`) and on the clean-failure path. A dirty failure keeps it, as now, so the session can be resumed.

Update the plan-loop description in `docs/plan/next-action-and-runner.md`, which says a missing session is reported for manual release.

Accepted gaps, needing no extra machinery: a loop that dies between the claim and writing the session file leaves a `planning` ticket the loop ignores (a person moves it back); a loop that dies between reading a record and deleting the session file leaves a harmless stale file, replaced at the next claim of that ticket.

Out of scope: `choose_ticket` still skips `to-plan` tickets with any owner. Clearing `owner:plan-loop` from tickets that already have it is a one-off edit.

## Acceptance Criteria

- [ ] A new test in `tests/test_planning.py` runs `chitty run --mode plan` on a `to-plan` ticket with a fake plan command that writes a valid plan record and moves the ticket to `to-approve`, and shows the ticket has no owner and no session file afterwards.
- [ ] `test_interrupted_ids` generates status, owner, session file and record presence, and asserts the selection is exactly the rule above. The other tests in `tests/test_planning.py` that set `--owner plan-loop` are updated to the new rule and pass.
- [ ] `test_run_plan_resumes_interrupted_session` also asserts the session file is gone afterwards, and a test shows a clean failure (back to `to-plan`) leaves no session file.
- [ ] A test shows a `planning` ticket with no session file is neither resumed nor reported. It replaces `test_run_plan_reports_interrupted_without_session`.

## History

- 2026-12-12T17:06:32Z lively-bronze-quail → to-plan
- 2026-12-12T17:06:42Z lively-bronze-quail: changed description
- 2026-12-12T17:06:56Z lively-bronze-quail: changed description, acceptance criteria
- 2026-12-12T17:07:02Z lively-bronze-quail to-plan → planning
- 2026-12-12T17:07:04Z lively-bronze-quail planning → cold-read
- 2026-12-12T17:07:25Z lively-bronze-quail: cold read
- 2026-12-12T17:07:27Z lively-bronze-quail cold-read → planning
- 2026-12-12T17:07:40Z lively-bronze-quail: changed description, acceptance criteria
- 2026-12-12T17:07:41Z lively-bronze-quail planning → cold-read
- 2026-12-12T17:08:10Z lively-bronze-quail: cold read
- 2026-12-12T17:08:11Z lively-bronze-quail cold-read → planning
- 2026-12-12T17:08:31Z lively-bronze-quail: changed description, acceptance criteria
- 2026-12-12T17:08:32Z lively-bronze-quail planning → cold-read
- 2026-12-12T17:08:54Z lively-bronze-quail: cold read
- 2026-12-12T17:08:55Z lively-bronze-quail cold-read → planning
- 2026-12-12T17:09:08Z lively-bronze-quail: changed description, acceptance criteria
- 2026-12-12T17:09:10Z lively-bronze-quail planning → cold-read
- 2026-12-12T17:09:35Z lively-bronze-quail: cold read
- 2026-12-12T17:09:36Z lively-bronze-quail cold-read → planning
- 2026-12-12T17:09:42Z lively-bronze-quail: changed description
- 2026-12-12T17:09:42Z lively-bronze-quail planning → to-approve
- 2026-12-12T17:09:44Z lively-bronze-quail: renumbered from TASK-DPQMMK
- 2026-12-19T19:06:36Z tidy-yellow-vole to-approve → todo
