---
title: Stale write after a branch retitle leaves two files for one ID
status: done
labels:
  - epic:TASK-376
created: 2026-11-21
---

## Description

A write that skips the current-version check (`Edit(skip_current_version=True)`, used by the runner, for example `src/chitty/run.py` around line 604) can leave two files for one ticket ID in the writing checkout. Reproduced on `main` at `8f8243f75`:

1. `TASK-1` is committed on `main` as `TASK-1--old-title.md`.
2. On branch `task-1`, `chitty edit TASK-1 --title "New title here"` commits it as `TASK-1--new-title-here.md`.
3. In the `main` checkout, `Repo.edit(TASK-1, Edit(status="error", note="x", skip_verdicts=True, skip_current_version=True))` fails with `cannot finalize task write with unresolved problems: ... TASK-1 is used by more than one file` and rolls back.

Cause: `Repo.find` returns the source copy from branch `task-1`, and `Repo._stored_task` (`src/chitty/store.py`) sets its path to `<this checkout>/<that ref's path>`. `Repo._save` then writes the new name while this checkout still has the old one.

Fix in `Repo._save`, before its title rename: find this checkout's working-tree file for the ID with `self._working_ticket_files(stored.id)`. If its path differs from `stored.path`, `git.move` it to `stored.path`, and put both paths in the returned `Change.paths` on every return, including the early return for unchanged content, so the commit records the rename. A title edit then renames from `stored.path` as now.

Out of scope: renaming files on ticket branches (keep it; Git follows the rename when the branch lands), the `path:` that `chitty show` prints for a branch copy, other writers that use `stored.path` directly (renumber, move and archive, `src/chitty/store.py` around lines 1741-1966), and writes that do not skip the current-version check (they already refuse with `latest committed version is on branch`).

No property test: the case needs a Git repository with a second branch, and the only input that matters is that the two file names differ.

## Acceptance Criteria

- [x] New test `tests/test_own_worktree_writes.py::TestOwnWorktreeWrites::test_stale_write_after_branch_retitle_keeps_one_file` follows the three steps in the description with `TASK-6`: after `os.chdir(self.worktree)` (as `test_cli_write_warns_after_main_change` does), retitle it with `chitty edit` (branch `task-6`, committed by autocommit), then make the step-3 edit through `Repo.open(self.root)`. The edit succeeds, `self.root/chitty/tasks` then holds exactly one `TASK-6--*.md`, named after the new title, `git status --porcelain` in `self.root` is empty, and `chitty check` in `self.root` reports no `used by more than one file`. It fails before the fix with `TASK-6 is used by more than one file`.
- [x] New test `tests/test_own_worktree_writes.py::TestOwnWorktreeWrites::test_stale_title_edit_after_branch_retitle_keeps_one_file`: same setup, but the step-3 edit is `Edit(title="Third name", skip_current_version=True)`. It succeeds, `self.root/chitty/tasks` holds only `TASK-6--third-name.md`, and `git status --porcelain` in `self.root` is empty. It fails before the fix with `FileNotFoundError`.
- [x] Regression tests: `tests/test_own_worktree_writes.py`, `tests/test_leave_doing_clean.py` and `tests/test_review_trailers.py` pass.

## Plan

Reproduce both stale writes in the existing worktree tests, then reconcile the checkout path before saving and include renamed paths in commits. Run the regression suite and full checks.

## Notes

### 2026-12-02T15:01:48Z lively-ebony-eel

Both new tests fail before the fix: the status edit reports duplicate TASK-6 files and the title edit raises FileNotFoundError.

### 2026-12-02T15:02:34Z lively-ebony-eel

Decided: a stale no-op after a retitle -> write the selected branch content as well as recording the rename, because the old checkout content otherwise retains the old title. Added a focused test.

### 2026-12-02T15:07:17Z lively-ebony-eel

Full check initially exposed a cached working-tree index during archive deletion; reconciliation now runs only for stale-allowed writes. The full check passes.

### 2026-12-02T15:14:04Z upbeat-lilac-heron

Reviewed: The stale-write fixes and their tests meet the criteria.
1: pass - The new test passes in the regression run; at the merge base with the branch test applied, pytest fails with `TASK-6 is used by more than one file`.
2: pass - The new test passes in the regression run; at the merge base with the branch test applied, pytest fails with `FileNotFoundError`.
3: pass - `.venv/bin/pytest -q tests/test_own_worktree_writes.py tests/test_leave_doing_clean.py tests/test_review_trailers.py`: 20 passed, 12 subtests passed.

## Summary

Reconcile the checkout filename before stale-allowed saves, preserving selected branch content and committing the rename. Added two reproductions and a no-op regression; make check passes.

## History

- 2026-11-21T07:57:57Z nimble-umber-gannet → backlog
- 2026-11-21T07:57:58Z nimble-umber-gannet: changed notes
- 2026-11-26T18:02:43Z brisk-bronze-adder: changed notes
- 2026-11-30T20:30:41Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:17Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T00:02:39Z plan-loop: changed owner
- 2026-12-02T00:02:39Z plan-loop to-plan → planning
- 2026-12-02T00:04:31Z plan-loop: changed title, description
- 2026-12-02T00:04:34Z plan-loop: replaced notes
- 2026-12-02T00:04:46Z plan-loop: changed acceptance criteria
- 2026-12-02T00:04:49Z plan-loop: changed acceptance criteria
- 2026-12-02T00:04:49Z plan-loop planning → cold-read
- 2026-12-02T00:07:23Z plan-loop: changed description, acceptance criteria
- 2026-12-02T00:07:23Z plan-loop cold-read → to-approve
- 2026-12-02T13:55:38Z human: changed owner
- 2026-12-02T13:55:38Z human to-approve → todo
- 2026-12-02T14:58:33Z lively-ebony-eel todo → doing
- 2026-12-02T15:01:02Z lively-ebony-eel: wrote the plan
- 2026-12-02T15:01:48Z lively-ebony-eel: changed notes
- 2026-12-02T15:02:34Z lively-ebony-eel: changed notes
- 2026-12-02T15:07:17Z lively-ebony-eel: changed notes, summary
- 2026-12-02T15:09:31Z lively-ebony-eel doing → review
- 2026-12-02T15:14:04Z upbeat-lilac-heron: changed notes; ticked acceptance criteria
- 2026-12-02T15:14:04Z upbeat-lilac-heron review → done
