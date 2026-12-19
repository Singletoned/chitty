---
title: 'Plan loop: claim tickets by status, not owner'
status: done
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

## Plan

Strengthen the no-session regression with the legacy plan-loop owner, verify it fails against the pre-fix implementation and passes with the fix, then run checks and hand off for review.

## Notes

### 2026-12-19T20:53:19Z calm-russet-marten

Regression tests before the fix: interrupted selection, successful and resumed session cleanup, and clean-failure cleanup failed. Clean failure also exposed that editing status while holding the plan lock is refused; restore status after releasing that lock.

### 2026-12-19T21:12:18Z witty-white-lapwing

Review failed (tests): The no-session test does not exercise the previous reporting behaviour.
1: pass - make test passed; test_run_plan_releases_ticket_it_planned fails on the base with the old owner claim.
2: pass - make test passed; test_interrupted_ids on the base fails because the old selector has no session argument. The generated cases check status, owner, sessions and records.
3: pass - make test passed; on the base test_run_plan_resumes_interrupted_session fails because the session remains, and test_run_plan_clean_failure_removes_session fails on the locked status edit.
4: fail - test_run_plan_ignores_planning_without_session passes unchanged on the base (pytest -q tests/test_planning.py -k 'ignores_planning_without_session': passed), since its ticket has no owner and the old selector already ignores it. Exercise a planning ticket with owner plan-loop and no session, and confirm the test fails against the base and passes here.

### 2026-12-19T21:25:51Z plucky-lilac-urchin

Regression verified: the no-session test with owner plan-loop fails against the pre-fix planning.py because it reports TASK-1 as needing manual release; it passes with the fix.

### 2026-12-19T21:37:44Z upbeat-bronze-kestrel

Reviewed: make check passed; .venv/bin/pytest -q tests/test_planning.py passed (97 tests). Tested the five relevant tests in a detached HEAD worktree with planning.py from the merge base; all five failed as expected.
1: pass - successful planning test passes; on base the old owner claim triggers the fake agent assertion.
2: pass - generated selector test passes; on base it fails with the old two-argument selector. Planning suite passes.
3: pass - resumed and clean-failure tests pass; on base the session remains after resumption and the clean failure cannot edit the locked ticket.
4: pass - no-session test passes; on base it reports TASK-1: no saved session; release it by hand. This resolves the earlier review finding.

## Summary

Plan loop claims by status and resumes only saved sessions; cleans up session files after records or clean failures. Strengthened the no-session regression to cover legacy plan-loop owners and verified it fails before the fix. make check and the focused test pass; the prior full suite passed in review.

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
- 2026-12-19T20:49:02Z calm-russet-marten todo → doing
- 2026-12-19T20:51:57Z calm-russet-marten: ran work with agent_command
- 2026-12-19T20:52:13Z calm-russet-marten: wrote the plan
- 2026-12-19T20:53:19Z calm-russet-marten: changed notes
- 2026-12-19T21:01:25Z calm-russet-marten: changed summary
- 2026-12-19T21:04:05Z calm-russet-marten: changed owner
- 2026-12-19T21:04:05Z calm-russet-marten doing → review
- 2026-12-19T21:08:41Z witty-white-lapwing: ran review with agent_command
- 2026-12-19T21:12:18Z witty-white-lapwing: changed acceptance criteria, notes
- 2026-12-19T21:12:18Z witty-white-lapwing review → doing
- 2026-12-19T21:24:31Z plucky-lilac-urchin: ran work with agent_command
- 2026-12-19T21:24:44Z plucky-lilac-urchin: wrote the plan
- 2026-12-19T21:25:51Z plucky-lilac-urchin: changed notes
- 2026-12-19T21:29:36Z plucky-lilac-urchin: changed owner, summary
- 2026-12-19T21:29:36Z plucky-lilac-urchin doing → review
- 2026-12-19T21:35:53Z upbeat-bronze-kestrel: ran review with agent_command
- 2026-12-19T21:37:44Z upbeat-bronze-kestrel: changed notes
- 2026-12-19T21:37:44Z upbeat-bronze-kestrel review → done
