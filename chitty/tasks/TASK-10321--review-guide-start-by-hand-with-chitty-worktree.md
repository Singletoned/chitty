---
title: "Review guide: start by hand with `chitty worktree`"
status: todo
labels:
  - epic:TASK-10260
  - untestable
owner: untestable
depends_on:
  - TASK-10322
  - TASK-10301
created: 2026-12-03
moved_from: TASK-CVXBPJ
---

## Description

`chitty worktree task <ID>` will prepare a `review` ticket (`TASK-10301` and the check ticket), but `src/chitty/roles/review.md` does not mention it, so a reviewer started by hand would still prepare the branch by hand.

In `src/chitty/roles/review.md`, replace:

> Review in the ticket's branch worktree. First run `git status --short`; if there are uncommitted changes, do not inspect or fix them: write a short `--summary` naming the dirty paths, set `-s blocked --owner human`, and stop.

with:

> Review in the ticket's branch worktree; if started by hand, in the one `chitty worktree task <ID>` prints. If it refuses for a conflict, check or forbidden change, fail the review. First run `git status --short`; for uncommitted changes, do not inspect or fix them: write a `--summary` naming the paths, set `-s blocked --owner human`, and stop.

The guide grows by about 20 words, because a hand-started reviewer otherwise never learns of the command.

Edits elsewhere in the file are `TASK-10294`.

## History

- 2026-12-03T23:36:03Z plan-loop → planning
- 2026-12-03T23:36:12Z plan-loop: changed dependencies
- 2026-12-03T23:39:09Z plan-loop planning → to-approve
- 2026-12-03T23:39:12Z plan-loop: renumbered from TASK-CVXBPJ
- 2026-12-04T09:10:56Z human: changed owner
- 2026-12-04T09:10:56Z human to-approve → todo
