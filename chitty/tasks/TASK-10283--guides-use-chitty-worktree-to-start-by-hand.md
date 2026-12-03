---
title: "Guides: use `chitty worktree` to start by hand"
status: todo
labels:
  - untestable
  - epic:TASK-10260
depends_on:
  - TASK-10282
created: 2026-12-03
moved_from: TASK-ZRJSEZ
---

## Description

Once `chitty worktree <kind> <name>` exists, tell agents to use it instead of naming and preparing worktrees by hand.

- `src/chitty/guide.md`: in the sentence "Outside ticket work, branch from it in a worktree as `plan/<name>` or `hotfix/<name>`", replace the hand-branching wording with `chitty worktree plan <name>` or `chitty worktree hotfix <name>`.
- `src/chitty/roles/work.md`: in the bullet "Work on one ticket per session. Start with `chitty show <ID>`.", add that work started by hand, with no ticket worktree, first runs `chitty worktree task <ID>` and works in the path it prints.
- `src/chitty/roles/plan.md`: in the bullet starting "Take `to-plan` tickets before `backlog`", replace "plan on a `plan/` branch" with "plan in the worktree `chitty worktree plan <name>` makes".

The first and third edits replace text. The second adds one line: today the work guide says to stay in a worktree that may not exist, and agents guess its name.

Do not edit the block in `AGENTS.md`; `chitty init` refreshes it on `main`. Out of scope: the worktree bullet in `work.md` that `TASK-567` rewords.

## History

- 2026-12-03T13:06:32Z plan-loop → planning
- 2026-12-03T13:07:04Z plan-loop: changed dependencies
- 2026-12-03T13:08:45Z plan-loop: changed owner
- 2026-12-03T13:08:45Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-ZRJSEZ
- 2026-12-03T19:32:56Z human: changed owner
- 2026-12-03T19:32:56Z human to-approve → todo
