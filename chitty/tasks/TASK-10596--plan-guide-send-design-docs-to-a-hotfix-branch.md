---
title: 'Plan guide: send design docs to a `hotfix/` branch'
status: to-approve
labels:
  - untestable
priority: low
created: 2026-12-21
moved_from: TASK-ZNH636
---

## Description

`chitty land` refuses a `plan/` branch that changes anything but ticket files. `src/chitty/roles/plan.md` tells planners to work in the worktree that `chitty worktree plan <name>` makes, but never mentions this limit. A planner committed a new design doc there beside the tickets, and learned of the limit only when `chitty land` refused. Moving the doc to another branch took a patch, a second worktree and a hand-edited rebase.

In `src/chitty/roles/plan.md`, change the bullet that starts "Take `to-plan` tickets before `backlog`" so that it says:

- the plan worktree takes ticket files only;
- any other file written while planning, such as a design doc, goes in a worktree made with `chitty worktree hotfix <name>`.

Every planner reads this guide, so add one short sentence at most, and make room by cutting "do bulk edits there too" from the same bullet: the text before it already says that the plan worktree lands all its edits.

Why guide text: `chitty land` already checks this and names the fix, but only after the planner has committed. `chitty worktree --help` and the general guide mention the split, and the planner still missed it. The plan guide is where planners are told which worktree to use.

Out of scope: letting `plan/` branches land other files. They land without running the repository's setup and checks, which is safe only for ticket files.

## History

- 2026-12-21T20:41:47Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:47Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:53Z quick-zinc-ibis: changed priority
- 2026-12-21T20:47:53Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-ZNH636
- 2026-12-22T15:56:36Z plan-loop to-plan → planning
- 2026-12-22T15:57:12Z plan-loop: replaced notes; changed title, labels, description
- 2026-12-22T15:57:16Z plan-loop: changed description
- 2026-12-22T15:57:17Z plan-loop planning → cold-read
- 2026-12-22T15:57:37Z plan-loop: cold read
- 2026-12-22T15:57:39Z plan-loop cold-read → planning
- 2026-12-22T15:57:49Z plan-loop planning → to-approve
