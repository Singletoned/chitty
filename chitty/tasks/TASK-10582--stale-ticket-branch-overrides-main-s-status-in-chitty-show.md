---
title: Stale ticket branch overrides main's status in chitty show
status: planning
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-MQ5NMW
---

## Description

In plinth on 2026-12-20, a reviewer under `chitty run` blocked TASK-10 on its `task-10` branch and worktree. A planner then moved TASK-10 back to `review` on `main` and landed; `chitty land` printed "TASK-10 also changed on refs/heads/task-10 (status there: blocked); merge or rebase it now". `chitty show` and `chitty list` kept reporting `blocked` from the stale branch, so the owner saw it as still blocked a day later, and `chitty run --ticket TASK-10` refused to start.

Resolving it cost several steps: merging `task-10` into a plan worktree conflicted on Notes and History; `chitty land` then failed with "rebase conflicts" because it rebases and cannot carry a merge commit; the fix was squashing with `git reset --soft main`, landing, then `git worktree remove` and `git branch -D task-10`.

Suggested: when a ticket is blocked on its branch and the runner has stopped, have the runner (or `chitty land` in the reviewer flow) merge the ticket file to `main` and remove the branch, so `main` is the single source of truth. Failing that, offer one command that merges a stale ticket branch's Notes and History into `main` and removes it, and name it in the warning.

## Notes

### 2026-12-21T20:41:48Z quick-zinc-ibis

Suggestion origin: plinth

## History

- 2026-12-21T20:41:48Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:48Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:37Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:37Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-MQ5NMW
- 2026-12-21T20:50:01Z plan-loop to-plan → planning
