---
title: 'Plan guide: say design docs go on a hotfix branch, not the plan branch'
status: planning
priority: low
created: 2026-12-21
moved_from: TASK-ZNH636
---

## Description

While planning an epic, I committed a new `docs/plan/` design file on the `plan/` worktree alongside the tickets, as the plan guide's "plan in the worktree `chitty worktree plan <name>` makes" suggests. `chitty land` then refused: "`plan/` branches land ticket files only: put other changes on a `chitty worktree hotfix <name>` branch". Moving the doc cost a patch, a hotfix worktree, an aborted rebase with conflicts, and a scripted `rebase -i` to drop the doc commits. `chitty guide plan` never mentions this limit. Either say in the plan guide that design docs go on a `hotfix/` branch, or let `plan/` branches land `docs/` changes made during planning.

## Notes

### 2026-12-21T20:41:47Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:47Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:47Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:53Z quick-zinc-ibis: changed priority
- 2026-12-21T20:47:53Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-ZNH636
- 2026-12-22T15:56:36Z plan-loop to-plan → planning
