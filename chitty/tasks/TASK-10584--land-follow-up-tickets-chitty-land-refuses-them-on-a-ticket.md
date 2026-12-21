---
title: 'Land follow-up tickets: `chitty land` refuses them on a ticket branch without code'
status: todo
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
