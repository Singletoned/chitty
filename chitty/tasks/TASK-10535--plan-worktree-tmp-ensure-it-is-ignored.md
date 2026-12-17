---
title: 'Plan worktree tmp/: ensure it is ignored'
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-DD6KHS
---

## Description

The plan-loop prompt tells planners to keep scratch files in the worktree's ignored tmp/. In sump, tmp/ is not in .gitignore. Committing a .gitignore fix on the plan branch made 'chitty land' refuse ('plan/ branches land ticket files only'), and untracked tmp/ files made it refuse again ('uncommitted changes: tmp/...'). It cost a rebase and moving the scratch files out. Fix: have 'chitty worktree plan' make sure tmp/ is ignored (e.g. via .git/info/exclude), or have land ignore tmp/.

## Notes

### 2026-12-17T20:20:48Z able-zinc-jay

Suggestion origin: sump

### 2026-12-17T20:22:17Z able-zinc-jay

Also reported from sump in TASK-TFGNZQ (dropped as duplicate).

## History

- 2026-12-17T20:20:47Z able-zinc-jay → backlog
- 2026-12-17T20:20:48Z able-zinc-jay: changed notes
- 2026-12-17T20:22:17Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DD6KHS
- 2026-12-17T20:29:41Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:20:41Z plan-loop: changed owner
- 2026-12-17T21:20:41Z plan-loop to-plan → planning
