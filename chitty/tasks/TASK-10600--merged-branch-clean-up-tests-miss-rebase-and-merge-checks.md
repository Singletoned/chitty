---
title: Merged-branch clean-up tests miss rebase and merge checks
status: backlog
created: 2026-12-21
moved_from: TASK-BGRHGS
---

## Description

`test_rebase_in_progress` and `test_merge_in_progress` in `tests/test_run_removes_merged_branches.py` pass without reaching the checks they name. Their helper `conflict` commits to the branch, so `main` does not contain it and `_remove_merged_branches` in `src/chitty/run.py` skips it before checking for a rebase or merge.

Make each test use a branch that `main` contains, with a clean worktree and the operation in progress, so that it fails if its check is removed.

## History

- 2026-12-21T21:18:23Z plan-loop → backlog
- 2026-12-21T21:21:43Z plan-loop: renumbered from TASK-BGRHGS
