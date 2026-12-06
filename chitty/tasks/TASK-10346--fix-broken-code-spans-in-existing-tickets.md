---
title: Fix broken code spans in existing tickets
status: todo
depends_on:
  - TASK-10347
created: 2026-12-04
moved_from: TASK-BVW9B8
---

## Description

`TASK-10349`, which turns `chitty check`'s "has broken backticks" warning into a refusal, waits on this ticket, because 29 existing tickets had broken backticks.

The repairs are already on `main`. A ticket branch cannot edit other tickets (Chitty reads them from `main` and refuses), so the planner made them in its `plan/` worktree and landed them with this plan. Each fix re-pairs the backticks the author meant, or puts a quoted message that contains backticks in double backticks.

The repair commit is `git log -1 --format=%H main -- chitty/tasks/archive/TASK-183--let-projects-make-the-separate-reviewer-check-a-warning.md`.

Work: make sure the ticket branch contains the repair commit (`git merge-base --is-ancestor <commit> HEAD`; rebase onto `main` if not), then run `chitty check`. Do not edit other tickets. If a warning remains, move this ticket to `to-plan` with a note naming the tickets.

Review: read `git show <commit> -- chitty/tasks` and check that each changed line says what it said before, with only backticks, spaces next to them, or one apostrophe in `TASK-183` changed, and that no criterion checkbox changed.

Out of scope: other `chitty check` warnings, such as word counts or the literal `_` warning on `TASK-131`.

## Acceptance Criteria

- [ ] `chitty check`, run on a ticket branch that contains the repair commit, reports no "has broken backticks" warning. No new test: the check itself is the test.

## History

- 2026-12-04T22:20:39Z sunny-fawn-kestrel → planning
- 2026-12-04T22:21:07Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:21:56Z sunny-fawn-kestrel cold-read → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-BVW9B8
- 2026-12-04T22:44:23Z able-ebony-dormouse todo → doing
- 2026-12-04T22:46:25Z able-ebony-dormouse: wrote the plan
- 2026-12-04T22:47:28Z able-ebony-dormouse: changed notes, summary
- 2026-12-04T22:47:28Z able-ebony-dormouse doing → blocked
- 2026-12-05T09:01:40Z mellow-ginger-raven: changed notes
- 2026-12-05T09:01:40Z mellow-ginger-raven blocked → todo
- 2026-12-05T12:12:23Z jolly-ginger-adder todo → doing
- 2026-12-05T12:15:11Z jolly-ginger-adder: changed owner, notes
- 2026-12-05T12:15:11Z jolly-ginger-adder doing → to-plan
- 2026-12-06T13:23:00Z plan-loop: changed owner
- 2026-12-06T13:23:00Z plan-loop to-plan → planning
- 2026-12-06T13:29:13Z plan-loop: replaced notes; changed description, acceptance criteria, summary; wrote the plan
- 2026-12-06T13:29:20Z plan-loop planning → cold-read
- 2026-12-06T13:31:57Z plan-loop: changed description, acceptance criteria
- 2026-12-06T13:31:57Z plan-loop cold-read → planning
- 2026-12-06T13:32:06Z plan-loop planning → cold-read
- 2026-12-06T13:33:45Z plan-loop: changed description
- 2026-12-06T13:33:45Z plan-loop cold-read → to-approve
- 2026-12-06T14:53:19Z human: changed owner
- 2026-12-06T14:53:19Z human to-approve → todo
