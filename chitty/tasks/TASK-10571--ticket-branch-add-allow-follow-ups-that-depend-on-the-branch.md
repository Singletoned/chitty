---
title: 'Ticket-branch add: allow follow-ups that depend on the branch ticket'
status: todo
labels:
  - epic:worker-tickets
created: 2026-12-21
moved_from: TASK-H82VW9
---

## Description

On a ticket branch (such as `task-12`), `chitty add` refuses every new ticket (`Repo.add` in `src/chitty/store.py`, added by TASK-10488). That also blocks follow-ups: work that can only start once this branch's work lands ("this is done; now X needs doing"). A follow-up belongs on the branch: it reaches `main` with the work, the reviewer sees it in the diff, and it disappears if the branch is dropped.

Change: on a ticket branch, `chitty add` succeeds when the new ticket's `depends_on` includes the branch's ticket, the ticket `ids.ticket_branch_id` names for the branch with the configured prefixes (as today). Otherwise it refuses as today, before writing anything. The refusal keeps naming `chitty suggest` and `chitty worktree plan`, and adds that a follow-up of this ticket is allowed with `--depends-on <branch ticket ID>`. The MCP `add` tool calls `Repo.add`, so it follows without a separate test.

Decided: the worker must pass `--depends-on` itself; `chitty add` does not add it automatically. Adding it automatically would let any ticket through, including a blocker of the branch's ticket, which would then exist only on a branch that cannot land until the blocker is done. Requiring the dependency stops a worker from filing an independent ticket, or a blocker, on the branch by accident.

Also update `src/chitty/roles/work.md` and `src/chitty/roles/review.md` to say that a follow-up of the current ticket may be added with `chitty add --depends-on <ID>`. In `work.md` this replaces "never add tickets on a ticket branch"; keep each guide the same length or shorter.

Landing is unchanged: the runner already renumbers provisional tickets it finds on a ticket branch, and the review-free `chitty land` path for ticket-only changes keeps refusing other tickets.

Out of scope: blockers of the branch's ticket (a separate ticket lets `chitty insist` handle them); plan, hotfix and other branches, and detached HEAD, which keep today's behaviour.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_provisional_ids.py::test_add_on_ticket_branch_requires_branch_dependency`: on a ticket branch whose ticket exists, with other existing tickets, `chitty add` with a drawn `--depends-on` list (any mix of the branch's ticket and other tickets, written in any form `--depends-on` accepts, possibly empty) succeeds exactly when the list includes the branch's ticket. On success the new ticket's stored `depends_on` holds every requested ticket, resolved. On refusal, `HEAD` and `git status --porcelain` are unchanged and the error names `--depends-on`.
- [ ] Regression tests: `tests/test_provisional_ids.py::test_add_on_ticket_branch_is_refused` (with no `--depends-on`), `tests/test_provisional_ids.py::test_add_on_main_is_sequential_and_feature_is_provisional` and `tests/test_land.py::test_ticket_branch_id` pass.
- [ ] `src/chitty/roles/work.md` and `src/chitty/roles/review.md` say a follow-up of the current ticket may be added with `chitty add --depends-on`, and neither guide is longer than before.

## History

- 2026-12-21T11:36:41Z brisk-indigo-wren → planning
- 2026-12-21T11:37:13Z brisk-indigo-wren planning → cold-read
- 2026-12-21T11:37:38Z brisk-indigo-wren: cold read
- 2026-12-21T11:37:39Z brisk-indigo-wren cold-read → planning
- 2026-12-21T11:39:23Z brisk-indigo-wren: changed description
- 2026-12-21T11:39:24Z brisk-indigo-wren: changed description
- 2026-12-21T11:39:25Z brisk-indigo-wren: changed acceptance criteria
- 2026-12-21T11:39:42Z brisk-indigo-wren planning → cold-read
- 2026-12-21T11:40:02Z brisk-indigo-wren: cold read
- 2026-12-21T11:40:03Z brisk-indigo-wren cold-read → planning
- 2026-12-21T11:40:15Z brisk-indigo-wren planning → todo
- 2026-12-21T11:40:17Z brisk-indigo-wren: renumbered from TASK-H82VW9
