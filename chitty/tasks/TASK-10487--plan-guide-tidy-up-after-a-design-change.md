---
title: 'Plan guide: tidy up after a design change'
status: dropped
labels:
  - untestable
  - owner:plan-loop
priority: medium
depends_on:
  - TASK-10502
created: 2026-12-12
moved_from: TASK-ZXC64Y
---

## Description

When a design changes after its tickets reached `todo`, runners may already be working to the old design. The person decided (2026-12-12) that a wasted worker run is acceptable and that one agent must not kill a sibling agent's process except in an emergency, but that planners need a clear way to tidy up. TASK-10502 and TASK-10501 add recalls: from the main checkout, `chitty edit <ID> -s to-plan --note <why>` (or `-s dropped --summary <why>`) on a running ticket records a recall, the status gates refuse it, and the runner applies it at its next gate. `src/chitty/roles/plan.md` says nothing about this today, so planners improvise.

### Change

Guide text only, in `src/chitty/roles/plan.md`, as one bullet next to the "Close a ticket" bullet. Make this true: when a design changes, the planner checks each affected ticket with `chitty show` and handles it by what it shows:

- `todo` and no run holds it: take it back for planning before rewriting it, and bring the plan worktree up to date with that change before editing there.
- A run holds it, or it is `doing` or `review`: recall it; never stop the agent's process.
- `done` with code the new design replaces: never reopen it; add a new ticket that replaces the code, naming the landed commit, and point dependents at the new ticket.

The worker chooses the exact commands, checked against the code (for example, Chitty refuses `todo` → `planning` when another planner planned the ticket). A ticket returned to `to-plan` needs nothing new: the existing bullets cover it.

Length: one short bullet, no examples. The guide should grow for this because the case is rare but costly, and planners otherwise work it out by hand.

Out of scope: any new command or runner change; the over-specification rules in the same file (TASK-10476).

## Summary

When a design changes after its tickets reach `todo`, planners have no written way to tidy up tickets that are already running or done, so they work it out by hand.


None needed now. The recall tickets make taking back a running ticket automatic: Chitty's own error messages name `--recall`, and tell the planner to add a replacement ticket when the ticket is already `done`.


You said you see little need for guide changes, and I agree: once the tool explains itself at the moment it refuses, a guide bullet that every planning session reads costs more than it gives. The alternative was one bullet in `src/chitty/roles/plan.md`.

## History

- 2026-12-12T11:17:58Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:59Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:18Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:18Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZXC64Y
- 2026-12-12T11:56:55Z plan-loop: changed owner
- 2026-12-12T11:56:55Z plan-loop to-plan → planning
- 2026-12-12T11:57:33Z plan-loop: changed description
- 2026-12-12T11:57:34Z plan-loop planning → cold-read
- 2026-12-12T11:58:01Z plan-loop: cold read
- 2026-12-12T11:58:02Z plan-loop cold-read → planning
- 2026-12-12T11:58:10Z plan-loop: changed description
- 2026-12-12T11:58:11Z plan-loop planning → cold-read
- 2026-12-12T11:58:39Z plan-loop: cold read
- 2026-12-12T11:58:40Z plan-loop cold-read → planning
- 2026-12-12T11:58:48Z plan-loop: changed description
- 2026-12-12T11:58:49Z plan-loop planning → cold-read
- 2026-12-12T11:59:29Z plan-loop: cold read
- 2026-12-12T11:59:31Z plan-loop cold-read → planning
- 2026-12-12T11:59:40Z plan-loop: changed description
- 2026-12-12T11:59:43Z plan-loop planning → cold-read
- 2026-12-12T12:00:26Z plan-loop: cold read
- 2026-12-12T12:00:27Z plan-loop cold-read → planning
- 2026-12-12T12:00:35Z plan-loop: changed description
- 2026-12-12T12:00:37Z plan-loop planning → cold-read
- 2026-12-12T12:01:10Z plan-loop: cold read
- 2026-12-12T12:01:12Z plan-loop cold-read → planning
- 2026-12-12T12:01:24Z plan-loop: changed description
- 2026-12-12T12:01:25Z plan-loop planning → cold-read
- 2026-12-12T12:01:58Z plan-loop: cold read
- 2026-12-12T12:01:59Z plan-loop cold-read → planning
- 2026-12-12T12:02:04Z plan-loop: changed description
- 2026-12-12T12:02:05Z plan-loop planning → cold-read
- 2026-12-12T12:02:32Z plan-loop: cold read
- 2026-12-12T12:02:33Z plan-loop cold-read → planning
- 2026-12-12T12:02:39Z plan-loop: changed description
- 2026-12-12T12:02:41Z plan-loop planning → cold-read
- 2026-12-12T12:03:04Z plan-loop: cold read
- 2026-12-12T12:03:05Z plan-loop cold-read → planning
- 2026-12-12T12:03:08Z plan-loop: replaced notes
- 2026-12-12T12:03:08Z plan-loop planning → to-approve
- 2026-12-12T21:46:27Z plan-loop: changed dependencies, description
- 2026-12-12T22:37:09Z plan-loop to-approve → planning
- 2026-12-14T11:58:24Z human: changed summary
- 2026-12-14T11:58:24Z human planning → dropped
