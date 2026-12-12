---
title: '`worktree detached` reuse: print the path'
status: planning
labels:
  - owner:plan-loop
priority: low
created: 2026-12-12
moved_from: TASK-D6WJJE
---

## Description

During review, rerunning chitty worktree detached for an existing detached worktree returned only an error, leaving command substitution empty and causing follow-on commands to target the wrong directory. Returning the existing worktree path, as task worktrees do, would make review scripts safer.

## Notes

### 2026-12-12T11:17:56Z plucky-zinc-wren

Suggestion origin: circuitry

## History

- 2026-12-12T11:17:56Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:56Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:15Z plucky-zinc-wren: changed title, priority
- 2026-12-12T11:20:15Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-D6WJJE
- 2026-12-12T12:09:42Z plan-loop: changed owner
- 2026-12-12T12:09:42Z plan-loop to-plan → planning
