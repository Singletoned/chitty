---
title: chitty land leaves the plan worktree and branch behind
status: backlog
created: 2026-12-07
moved_from: TASK-EKWW7B
---

## Description

In taidy on 2026-12-04 I made a plan worktree with `chitty worktree plan inbox`, edited and renumbered tickets there, and ran `chitty land` in it. It printed `landed 88354cb...` and fast-forwarded `main`, but left `.worktrees/plan-inbox` and the branch `plan/inbox` in place, both at the landed commit. I removed them by hand with `git worktree remove .worktrees/plan-inbox && git branch -d plan/inbox`.

Once a `plan/` (or `hotfix/`) branch has landed there is nothing left to do in it, so a leftover worktree is just clutter that later sessions have to inspect and judge before deleting. `chitty guide plan` does not say whether the planner should clean up either.

What would have prevented it: have `chitty land` remove a `plan/` or `hotfix/` worktree and delete its branch after a successful fast-forward, when the worktree is clean (it would need to run the removal from outside the worktree, or print the exact command when run from inside it). If it should stay deliberately, say so in the `land` output and the plan guide.

## Notes

### 2026-12-07T21:40:13Z kind-ochre-toad

Suggestion origin: taidy

## History

- 2026-12-07T21:40:13Z kind-ochre-toad → backlog
- 2026-12-07T21:40:13Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-EKWW7B
