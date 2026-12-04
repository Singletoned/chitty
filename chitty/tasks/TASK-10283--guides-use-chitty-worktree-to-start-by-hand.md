---
title: "Guides: use `chitty worktree` to start by hand"
status: done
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

## Plan

Update src/chitty/guide.md, src/chitty/roles/work.md, and src/chitty/roles/plan.md to direct hand-started work to chitty worktree (plan, hotfix, task) without touching AGENTS.md or TASK-567's bullet. Commit and hand off for review.

## Notes

### 2026-12-04T09:58:11Z jolly-ginger-quail

Reviewed: three guide edits.
1: pass - `guide.md` sentence now uses `chitty worktree plan <name>` / `chitty worktree hotfix <name>`; `chitty worktree --help` lists `{task|plan|hotfix} NAME` (TASK-10282 is `done`).
2: pass - `work.md` start bullet adds `chitty worktree task <ID>` and working in the path it prints; `cli.py` does `click.echo(path)`.
3: pass - `plan.md` replaces "plan on a `plan/` branch" with the worktree command.
4: pass - `AGENTS.md` block and TASK-567's bullet untouched; `pytest -k "guide or agents or init"`: 116 passed.
Note: TASK-567 edits the adjacent `work.md` bullet, so whichever lands second needs a trivial rebase.

## Summary

Updated src/chitty/guide.md, src/chitty/roles/work.md, and src/chitty/roles/plan.md to direct hand-started plan, hotfix, and task work to chitty worktree without modifying AGENTS.md or TASK-567's bullet.

## History

- 2026-12-03T13:06:32Z plan-loop → planning
- 2026-12-03T13:07:04Z plan-loop: changed dependencies
- 2026-12-03T13:08:45Z plan-loop: changed owner
- 2026-12-03T13:08:45Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-ZRJSEZ
- 2026-12-03T19:32:56Z human: changed owner
- 2026-12-03T19:32:56Z human to-approve → todo
- 2026-12-03T23:09:28Z youthful-jade-puffin: wrote the plan
- 2026-12-03T23:09:28Z youthful-jade-puffin todo → doing
- 2026-12-03T23:16:28Z youthful-jade-puffin: changed summary
- 2026-12-03T23:16:28Z youthful-jade-puffin doing → review
- 2026-12-04T09:58:11Z jolly-ginger-quail: changed notes
- 2026-12-04T09:58:11Z jolly-ginger-quail review → done
