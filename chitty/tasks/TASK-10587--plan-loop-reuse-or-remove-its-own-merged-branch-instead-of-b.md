---
title: 'Plan loop: reuse or remove its own merged branch instead of blocking'
status: planning
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-PGNHG5
---

## Description

The plan loop names its branch `plan/loop-task-<id>`, and `run.py` refuses to create a worktree when that branch already exists (`branch ... already exists`). Run cleanup only removes plan branches older than `PLAN_BRANCH_RETENTION` (24 hours). So a ticket that returns to `to-plan` within 24 hours of its previous plan session is set to `blocked` by the loop. This happened to TASK-10513 on 2026-12-18 at 08:45: its previous session's branch (from 2026-12-17 12:10) had no commits that weren't on `main`, and its worktree was clean. A person had to notice it, remove the worktree and branch, and unblock the ticket.

Need: when the loop's own branch for the ticket is fully merged into `main` and its worktree is clean, remove it (or reset and reuse it) and carry on. Block only when the branch holds unmerged work or the worktree is dirty.

## Notes

### 2026-12-21T20:41:43Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:42Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:43Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:32Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:32Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-PGNHG5
- 2026-12-21T21:15:40Z plan-loop to-plan → planning
