---
title: 'Reviewer blocks a ticket: land it on `main` when its branch has no code'
status: todo
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-MQ5NMW
---

## Description

When a reviewer under `chitty run` blocks a ticket, the new status stays on the ticket's branch, even if that branch has no code to review. While that branch exists, Chitty reads the ticket from it and ignores later edits on `main`.

This happened to `plinth TASK-10` on 2026-12-19. The reviewer blocked it. A planner later moved it back to `review` on `main`, but `chitty show` and `chitty list` still said `blocked`, and `chitty run --ticket TASK-10` refused to start. Clearing it took a manual merge, squash and branch removal.

The runner already avoids this after a work session: in `_run_ticket_with_log` (`src/chitty/run.py`), when the new status is `blocked` or `dropped` and `_branch_has_work` is false, it calls `land` to put the ticket change on `main`. The condition `action.mode == "work"` leaves out reviews.

Change: apply the same rule after a review session. Keep the rest of that code as it is, including the `not landed <ID>: <error>` message when landing fails. In `docs/plan/next-action-and-runner.md`, say that a ticket blocked or dropped in a work or review session lands at once when its branch changes only that ticket's file. (`_branch_has_work` ignores everything under `chitty/`, but `land` then refuses a branch that changes any other file, so the sentence is true without changing either.)

Out of scope:

- Branches with code. The ticket stays on its branch, because the code there is not reviewed.
- Repair sessions, and the runner's own block for uncommitted files before a review.
- Removing the branch or worktree. Once landed they match `main`, so Chitty reads `main`, and the next run reuses them.

## Acceptance Criteria

- [ ] In `tests/test_run_lands_ticket_only_branch.py`, a new test runs `chitty run --mode review` on a ticket in `review` whose `task-1` branch changes only the ticket file, with a fake reviewer that sets `blocked`. Afterwards `main`'s copy is `blocked` with the reviewer's note, and after `chitty edit TASK-1 -s review` in the main checkout, `chitty show TASK-1` says `review`. The test fails without the change. (No property test: this is one condition around real Git and an agent process, and `tests/test_property_branch_work.py` already covers the ticket-only rule.)
- [ ] Regression tests: a second new test in that file does the same with a code file also committed on `task-1`. Afterwards `main`'s copy is not `blocked`, the code file is not on `main`, and `chitty show TASK-1` says `blocked`. The existing tests in that file still pass.

## History

- 2026-12-21T20:41:48Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:48Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:37Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:37Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-MQ5NMW
- 2026-12-21T20:50:01Z plan-loop to-plan → planning
- 2026-12-21T20:58:14Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T20:58:18Z plan-loop planning → cold-read
- 2026-12-21T20:58:38Z plan-loop: cold read
- 2026-12-21T20:58:39Z plan-loop cold-read → planning
- 2026-12-21T20:58:46Z plan-loop: changed description
- 2026-12-21T20:58:48Z plan-loop planning → cold-read
- 2026-12-21T20:59:18Z plan-loop: cold read
- 2026-12-21T20:59:20Z plan-loop cold-read → planning
- 2026-12-21T20:59:26Z plan-loop planning → to-approve
- 2026-12-21T21:44:33Z human to-approve → todo
