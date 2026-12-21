---
title: 'Inbox pull: naming the project fails in a plan worktree'
status: planning
labels:
  - bug
priority: low
created: 2026-12-21
moved_from: TASK-JTD86W
---

## Description

`chitty inbox chitty --pull` in the main checkout refuses with "run `chitty worktree plan inbox`, pull there, then `chitty land`". Following that, the same command in `.worktrees/plan-inbox` fails with "Error: project 'chitty' is registered to /Users/singletoned/src/singletoned/chitty". Only `chitty inbox --pull` (no project) works there. Seen 2026-12-21 on `main` at f2cd8489e.

Need: in a linked worktree of the registered checkout, accept the project name as that project (or have the refusal on `main` print the exact command that will work). Cost: one failed command and a guess.

## Notes

### 2026-12-21T22:01:55Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T22:01:54Z quick-zinc-ibis → backlog
- 2026-12-21T22:01:55Z quick-zinc-ibis: changed notes
- 2026-12-21T22:02:14Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T22:02:14Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T22:02:23Z quick-zinc-ibis: renumbered from TASK-JTD86W
- 2026-12-21T22:07:41Z plan-loop to-plan → planning
