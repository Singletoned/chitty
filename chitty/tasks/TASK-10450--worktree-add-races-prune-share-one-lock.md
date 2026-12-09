---
title: 'Worktree add races prune: share one lock'
status: todo
created: 2026-12-09
moved_from: TASK-D3QC69
---

## Description

Two runners started together can fail with `fatal: could not open '.git/worktrees/task-1/gitdir' for writing: No such file or directory`. This made `tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets` fail once on Linux while TASK-10402 landed.

Cause: `git worktree prune` in one process can delete the metadata of a worktree that another process is still adding. Chitty runs both with no shared lock.

Fix:

- Add `locks.worktree_lock(root)` in `src/chitty/locks.py`: an exclusive `flock` on `<git common dir>/chitty/run/worktree.lock`, shaped like `landing_lock`. The common dir makes it shared by the main checkout and every linked worktree.
- Add `run.worktree_git(root, *args)` in `src/chitty/run.py`: `with locks.worktree_lock(root): return run_git(root, "worktree", *args)`. It holds the lock only for that one Git command.
- Move these calls onto it, and delete `git.prune_worktrees` (`git.py` cannot import `locks`: `locks` imports `config`, which imports `git`):
  - `git.prune_worktrees` in `_remove_merged_branches` and in `create_worktree`;
  - `git worktree add` in `create_worktree` (detached and named) and in `_worktree` (both branches).

Out of scope: Git commands run by hand or by other tools; the printed recovery command in `src/chitty/planning.py`; `git worktree list` and `remove`, which cannot delete another worktree's entry. No property test: the race is between external Git processes, with no pure core. No test per call site: the helper test plus the search in criterion 2 cover them.

## Acceptance Criteria

- [ ] New test `tests/test_main_checkout_lock.py::test_worktree_git_waits_for_worktree_lock`: while another process holds `.git/chitty/run/worktree.lock` in the main checkout (the file's `hold_lock` pattern), `run.worktree_git(<linked worktree root>, "add", ...)` called in a thread is still running after 2 seconds and the new worktree does not exist; after release it finishes and the worktree exists.
- [ ] `rg -n -U 'git\(\s*[^)]*"worktree",\s*"(add|prune)"' src/chitty/run.py src/chitty/git.py` finds nothing (today it finds the four adds in `run.py` and the prune in `git.py`), and `rg -n prune_worktrees src tests` finds nothing.
- [ ] Regression tests: `tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets` and `make test` pass.

## History

- 2026-12-09T21:08:20Z quick-white-gannet → backlog
- 2026-12-09T21:08:20Z quick-white-gannet: changed notes
- 2026-12-09T21:18:40Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-D3QC69
- 2026-12-09T21:27:37Z plan-loop: changed owner
- 2026-12-09T21:27:37Z plan-loop to-plan → planning
- 2026-12-09T21:30:24Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-09T21:30:35Z plan-loop planning → cold-read
- 2026-12-09T21:30:58Z plan-loop: cold read
- 2026-12-09T21:31:00Z plan-loop cold-read → planning
- 2026-12-09T21:31:17Z plan-loop: changed description, acceptance criteria
- 2026-12-09T21:31:25Z plan-loop: changed acceptance criteria
- 2026-12-09T21:31:38Z plan-loop: changed acceptance criteria
- 2026-12-09T21:31:42Z plan-loop planning → cold-read
- 2026-12-09T21:32:02Z plan-loop: cold read
- 2026-12-09T21:32:05Z plan-loop cold-read → planning
- 2026-12-09T21:32:21Z plan-loop: changed description
- 2026-12-09T21:32:24Z plan-loop planning → cold-read
- 2026-12-09T21:32:47Z plan-loop: cold read
- 2026-12-09T21:32:51Z plan-loop cold-read → planning
- 2026-12-09T21:33:03Z plan-loop: changed acceptance criteria
- 2026-12-09T21:33:15Z plan-loop: changed description, acceptance criteria
- 2026-12-09T21:33:18Z plan-loop planning → cold-read
- 2026-12-09T21:33:42Z plan-loop: cold read
- 2026-12-09T21:33:44Z plan-loop cold-read → planning
- 2026-12-09T21:33:50Z plan-loop planning → to-approve
- 2026-12-09T22:46:03Z human: changed owner
- 2026-12-09T22:46:03Z human to-approve → todo
