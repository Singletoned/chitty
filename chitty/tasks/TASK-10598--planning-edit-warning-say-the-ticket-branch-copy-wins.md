---
title: 'Planning edit warning: say the ticket branch copy wins'
status: backlog
labels:
  - bug
created: 2026-12-21
moved_from: TASK-VJHM5P
---

## Description

When a planner edits a ticket on a `plan/` branch and the ticket's own `task-<n>` branch also changed it, Chitty warns: `<ID> also changed on refs/heads/task-<n> (status there: blocked); merge or rebase it now and resolve any conflict` (`branch_change_warning`, `src/chitty/store.py`).

It does not say that Chitty keeps reading the `task-<n>` copy, so the planner's edit has no effect after it lands. Merging also fails later, because `chitty land` rebases. This cost a planner several steps on `plinth TASK-10` (2026-12-20).

Suggested: when the other branch is the ticket's own, say that Chitty reads that copy and tell the planner to make the edit there, naming its worktree if it has one. `Repo._require_current_version` already words this for edits in the main checkout.

TASK-10582 stops this for reviewed tickets whose branch has no code. It still happens when the branch has code.

## History

- 2026-12-21T20:58:15Z plan-loop → backlog
- 2026-12-21T20:59:29Z plan-loop: renumbered from TASK-VJHM5P
