---
title: "`chitty worktree task`: rebase reused branches"
status: todo
labels:
  - epic:TASK-10260
created: 2026-12-04
moved_from: TASK-H39H8W
---

## Description

`chitty run` rebases a work ticket's branch onto `main` before setup (`_rebase_work_worktree` in `src/chitty/run.py`). `chitty worktree task <ID>` (`create_worktree` in the same file) does not, so a person or agent who starts by hand may work on an old base. The person decided (2026-12-04) that it should rebase the same way, so people and agents start from the same state.

In `create_worktree`, for a ticket that is not in `review`, call `_rebase_work_worktree` after `_worktree` and before setup, while the run lock is held. Pass `stop_on_conflict=not git.uncommitted_paths(worktree)`, as `_run_locked` does:

- Clean worktree with conflicts: leave the rebase in progress, skip setup, and raise `ChittyError` (exit 1) with an error naming the worktree and telling the user to finish with `git rebase --continue` or `git rebase --abort`, then run `chitty worktree task <ID>` again. Running it before then fails with `_worktree`'s existing "unfinished rebase" error, as intended.
- Uncommitted work with conflicts: `_rebase_work_worktree` aborts and restores the work; carry on with setup on the old base.

Remove the now-stale comment above `_rebase_work_worktree` ("Used by the work runner when its rebase integration lands"). Update `docs/plan/cli.md` (`worktree` section) and the `chitty worktree task` paragraph in `README.md` to say it rebases.

Out of scope: `review` tickets (the runner merges `main` into those, it does not rebase them); claiming the ticket (`TASK-10305`).

## Acceptance Criteria

- [ ] New test `tests/test_worktree_command.py::test_task_rebases_reused_branch`: `task-1` has a work commit and `main` then gets a new commit; after `chitty worktree task 1`, `main` is an ancestor of the worktree's `HEAD` and the work commit's change is still there.
- [ ] New test `tests/test_worktree_command.py::test_task_stops_on_rebase_conflict`: a clean `task-1` worktree and `main` change the same line of one file; `chitty worktree task 1` exits 1, stderr names the worktree and `git rebase --continue`, a rebase is in progress there, and setup did not run. Example tests only: the rebase runs real Git, and `tests/test_rebase_work_worktree.py` already covers the uncommitted-work case.
- [ ] Regression tests: `tests/test_worktree_command.py::test_task_reuses_branch_and_worktree` and `tests/test_rebase_work_worktree.py` pass.

## History

- 2026-12-04T11:58:52Z plan-loop → planning
- 2026-12-04T11:59:18Z plan-loop: changed acceptance criteria
- 2026-12-04T12:00:11Z plan-loop planning → cold-read
- 2026-12-04T12:02:10Z plan-loop: changed description
- 2026-12-04T12:02:27Z plan-loop cold-read → to-approve
- 2026-12-04T12:02:38Z plan-loop: renumbered from TASK-H39H8W
- 2026-12-04T19:57:46Z human: changed owner
- 2026-12-04T19:57:46Z human to-approve → todo
