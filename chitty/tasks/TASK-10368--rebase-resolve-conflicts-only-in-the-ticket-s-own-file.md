---
title: "Rebase: resolve conflicts only in the ticket's own file"
status: todo
labels:
  - epic:plan-loop
priority: high
difficulty: low
created: 2026-12-06
moved_from: TASK-D34KNJ
---

## Description

When Chitty rebases a ticket's branch onto `main` in `_rebase_work_worktree` (`src/chitty/run.py`, used by `chitty worktree task` and the runner's work mode), it stops on any conflict. A common conflict is only in that ticket's own file: `main` reformats or edits every ticket (the mdformat reformat in 7a26d3ae9 changed title quoting) while the branch edits the ticket. `chitty run --mode plan` then stopped on TASK-10185, and a person resolved it by hand by taking the branch's ticket file at each step.

On its own branch the branch's copy of the ticket is the one Chitty reads. So in `_rebase_work_worktree`, after `git.rebase_onto` returns conflicted paths: while every conflicted path is a file of the ticket being rebased (any `chitty/tasks` path whose name starts `<ID>--`, so a renamed file still matches), run `git checkout --theirs` on those paths, `git add` them and `git rebase --continue` (with `GIT_EDITOR=true`), then read the conflicted paths again. When the rebase finishes, carry on as after a clean rebase. A conflicted ticket path counts as the ticket's own only when both sides still have the file (a content conflict); a modify/delete or rename conflict counts as another path. This loop runs whether or not `stop_on_conflict` is set; at the first step with any other conflicted path, behave exactly as now (stop, or abort and restore the saved work). Put the `checkout --theirs`, `add` and `rebase --continue` steps in small helpers in `src/chitty/git.py`, next to `rebase_onto`. Only conflicting steps take the branch's copy; a change `main` made to the ticket in such a step is lost, which is accepted.

## Acceptance Criteria

- [ ] A new test in `tests/test_worktree_command.py`, `test_task_resolves_own_ticket_conflict`, built like `test_task_stops_on_rebase_conflict`: `main` and branch `task-1` each replace the same Description line of TASK-1's file with different text. `chitty worktree task 1` exits 0; afterwards `git merge-base --is-ancestor main HEAD` succeeds in the worktree, no rebase is in progress, and the worktree's ticket file contains the branch's line and not `main`'s.
- [ ] The existing `tests/test_worktree_command.py::test_task_stops_on_rebase_conflict` passes unchanged (regression test): a conflict in another file still stops with the same message.

## History

- 2026-12-06T09:21:06Z witty-silver-jay → cold-read
- 2026-12-06T09:21:16Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T09:21:31Z witty-silver-jay: changed acceptance criteria
- 2026-12-06T09:23:08Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T09:23:59Z witty-silver-jay: changed description
- 2026-12-06T09:24:30Z witty-silver-jay cold-read → todo
- 2026-12-06T09:24:35Z witty-silver-jay: renumbered from TASK-D34KNJ
