---
title: Claim hand-started work so `chitty run` skips it
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-03
moved_from: TASK-HRT4V8
---

## Description

Found in the `TASK-10260` review (2026-12-03). Needs planning.

`chitty run` rebases the ticket branch onto `main`, claims a `todo` ticket (`doing`) on that branch, runs setup and check, and holds the run lock while the agent works. `chitty worktree task <ID>` only makes the worktree and runs setup; `create_worktree` (`src/chitty/run.py`) releases the lock when setup ends. `src/chitty/roles/work.md` never tells a worker to set `doing`. So a hand-started worker can forget to claim, and even an unowned `doing` ticket can be picked by `chitty run` (`skip_reason` in `src/chitty/selection.py` skips owned tickets, and a lock skips running ones).

To settle: whether `chitty worktree task` claims a `todo` ticket and sets an owner for it, what clears the owner, whether it rebases a reused branch as `_rebase_work_worktree` does, and whether a claim on the ticket branch is visible to `chitty next` in the main checkout.

## History

- 2026-12-03T20:26:17Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-HRT4V8
- 2026-12-04T09:16:23Z plan-loop: changed owner
- 2026-12-04T09:16:23Z plan-loop to-plan → planning
