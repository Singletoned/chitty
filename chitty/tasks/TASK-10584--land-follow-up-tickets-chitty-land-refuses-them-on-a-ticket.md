---
title: 'Land follow-up tickets: `chitty land` refuses them on a ticket branch without code'
status: done
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-NMNCR2
---

## Description

`chitty land` refuses a ticket branch that changes only ticket files if the branch also holds a follow-up ticket. The error is `changes outside TASK-1: chitty/tasks/TASK-2--follow.md`. The guides tell workers and reviewers to create that follow-up there, with `chitty add --depends-on <ID>`, so the branch cannot land without moving files by hand.

The same follow-up lands when the branch also changes code, because that goes through a different path. Only `land` in `src/chitty/land.py` refuses. `chitty run` also calls it when a worker returns a ticket to `to-plan` without changing code, so it has the same fault.

Change: on a ticket branch, `land` also accepts a new ticket whose `depends_on` includes the branch's ticket. This is the rule `chitty add` already applies on a ticket branch. New means it has the provisional ID that `chitty add` gives a ticket on a branch. Follow-ups get the same ticket check as the branch's own ticket.

`land` still refuses, with the same `changes outside <ID>` error:

- a new ticket that does not depend on the branch's ticket
- a change to a ticket already on `main`, even one that depends on the branch's ticket.

The error lists only the refused paths, as they are named on the branch. Today it shows the number `land` gave a provisional ticket, but refusing undoes that numbering, so the named file does not exist.

Update the sentence in `docs/plan/pipeline-and-feedback.md` that says a ticket branch lands without review when its only changes are to its own ticket. The guides in `src/chitty/roles/` are already right, so leave them alone.

Out of scope: branches that change code, and `plan/` and `hotfix/` branches.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_land.py::test_land_ticket_branch_follow_ups`: a ticket branch without code changes its own ticket and adds one or more valid new tickets with provisional IDs, each depending on any subset of the branch's ticket and another ticket on `main`. Landing succeeds exactly when every new ticket depends on the branch's ticket. On success, `main` has every new ticket, with a sequential ID and its `depends_on` unchanged. On refusal, the error lists exactly the branch paths of the new tickets that do not depend on the branch's ticket, and `main` and the branch are unchanged.
- [ ] `tests/test_land.py::test_task_land_guards` has a new case where a follow-up depends on the branch's ticket but fails the ticket check. Landing is refused with the check's error, and `main` and the branch are unchanged.
- [ ] Regression tests: the other cases of `tests/test_land.py::test_task_land_guards` pass, with one added where the branch edits a ticket already on `main` that depends on the branch's ticket, which is refused. `tests/test_land.py::test_land_ticket_branch` and `tests/test_run_lands_ticket_only_branch.py` pass.

## Plan

Strengthen the invalid follow-up guard to require the ticket check error, verify it fails on the merge base and passes on the fix, then run checks and hand off.

## Notes

### 2026-12-21T22:30:57Z golden-hazel-urchin

Before fix: property fails for valid follow-up (refused as TASK-3) and invalid follow-up (error names renumbered path); guard for invalid follow-up also fails before ticket check.

### 2026-12-21T22:51:00Z zesty-umber-otter

Review failed (tests): The new invalid-follow-up guard does not demonstrate that landing checks permitted follow-ups: it also passes on the unmodified base. Choose a follow-up that passes any earlier validation but fails the ticket check, or otherwise exercise and prove the check in this landing path.
1: pass - The property passes on the branch; with the branch test applied to the merge base, pytest fails for [(True, False)] with changes outside TASK-1 naming TASK-3, and for [(False, False)] with the numbered path instead of TASK-ABC0.
2: fail - On the merge base with the branch test applied, PYTHONPATH=<base>/src <ticket-worktree>/.venv/bin/pytest -q tests/test_land.py::test_task_land_guards passed all 7 subtests, including invalid-follow-up. The review requires non-regression tests to fail without the change.
3: pass - pytest -q tests/test_land.py::test_task_land_guards tests/test_land.py::test_land_ticket_branch tests/test_run_lands_ticket_only_branch.py passed, including the existing-follow-up guard. make check passed.

### 2026-12-21T23:07:17Z mellow-hazel-crane

The original invalid-priority guard fails during provisional renumbering, before the landing ticket check. Strengthening the assertion confirmed this on both base and current code; investigating a check-only fixture.

### 2026-12-21T23:08:41Z mellow-hazel-crane

The invalid-follow-up guard disables autocommit in its fixture so renumbering does not check first. Against merge base 06a714550c91 the guard fails with changes outside TASK-1; on this branch it passes and asserts the ticket check error and invalid priority. Focused landing tests and make check pass.

### 2026-12-21T23:21:13Z lively-umber-yellowhammer

Reviewed: The earlier invalid-follow-up test finding is resolved.
1: pass - The property passes on the branch; with its test applied to merge base 7ed3efa28, pytest fails for [(True, False)] because the valid follow-up is refused and [(False, False)] because the error names TASK-3 instead of TASK-ABC0.
2: pass - The invalid-follow-up guard passes on the branch; on the merge base it fails expecting ticket check failed but receiving changes outside TASK-1. It asserts the invalid priority error and unchanged branches.
3: pass - The guard, ticket-branch and runner regression tests pass, including the existing-follow-up case. Focused pytest: 8 passed, 9 subtests passed; make check passed.

## Summary

Ticket-only landing accepts new provisional follow-ups depending on the branch ticket, checks them, and reports refused branch paths before renumbering. Added property and guard coverage, including a check-specific invalid follow-up verified against the merge base; updated the pipeline description. Focused landing tests and make check pass.

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:52Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:39Z quick-zinc-ibis: changed title, labels, priority, notes
- 2026-12-21T20:47:39Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-NMNCR2
- 2026-12-21T21:10:33Z plan-loop to-plan → planning
- 2026-12-21T21:12:10Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T21:12:15Z plan-loop planning → cold-read
- 2026-12-21T21:12:47Z plan-loop: cold read
- 2026-12-21T21:12:49Z plan-loop cold-read → planning
- 2026-12-21T21:13:02Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:13:04Z plan-loop planning → cold-read
- 2026-12-21T21:13:31Z plan-loop: cold read
- 2026-12-21T21:13:32Z plan-loop cold-read → planning
- 2026-12-21T21:13:43Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:13:45Z plan-loop planning → cold-read
- 2026-12-21T21:14:18Z plan-loop: cold read
- 2026-12-21T21:14:19Z plan-loop cold-read → planning
- 2026-12-21T21:14:29Z plan-loop planning → to-approve
- 2026-12-21T21:45:06Z human to-approve → todo
- 2026-12-21T22:24:09Z golden-hazel-urchin todo → doing
- 2026-12-21T22:28:46Z golden-hazel-urchin: ran work with agent_command
- 2026-12-21T22:28:59Z golden-hazel-urchin: wrote the plan
- 2026-12-21T22:30:57Z golden-hazel-urchin: changed notes
- 2026-12-21T22:41:26Z golden-hazel-urchin: changed owner, summary
- 2026-12-21T22:41:26Z golden-hazel-urchin doing → review
- 2026-12-21T22:46:48Z zesty-umber-otter: ran review with agent_command
- 2026-12-21T22:51:00Z zesty-umber-otter: changed acceptance criteria, notes
- 2026-12-21T22:51:00Z zesty-umber-otter review → doing
- 2026-12-21T23:05:21Z mellow-hazel-crane: ran work with agent_command
- 2026-12-21T23:05:47Z mellow-hazel-crane: wrote the plan
- 2026-12-21T23:07:17Z mellow-hazel-crane: changed notes
- 2026-12-21T23:08:41Z mellow-hazel-crane: changed notes, summary
- 2026-12-21T23:12:24Z mellow-hazel-crane: changed owner
- 2026-12-21T23:12:24Z mellow-hazel-crane doing → review
- 2026-12-21T23:17:56Z lively-umber-yellowhammer: ran review with agent_command
- 2026-12-21T23:21:13Z lively-umber-yellowhammer: changed notes
- 2026-12-21T23:21:13Z lively-umber-yellowhammer review → done
