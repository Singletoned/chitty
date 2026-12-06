---
title: Return to planning ends the ticket's branch
status: done
labels:
  - epic:plan-loop
  - needs-minor
priority: high
difficulty: medium
created: 2026-12-06
moved_from: TASK-F7MPCJ
---

## Description

When a work or review session under `chitty run` leaves its ticket in `to-plan` and its branch has code, the runner keeps the branch and worktree (`tests/test_run_return_to_planning.py` and `test_code_change_does_not_land` assert this; only a work session's ticket-only branch lands, in the block near `_branch_has_work` in `src/chitty/run.py`). The ticket's status then lives only on its branch, it is planned there, and its next worker inherits the old attempt. Decided with the person on 2026-12-06: a ticket sent back to `to-plan` returns to `main`, and its code is kept only as commit hashes in a note.

In `_run_ticket_with_log`, the existing block keeps handling work sessions that leave `blocked` or `dropped`, unchanged. Add handling for work and review sessions that are not repairs (`repairing` is false) and leave the ticket in `to-plan`:

1. Code commits: `git rev-list --reverse <main>..HEAD`, keeping each commit that touches any path `is_ticket_path` rejects (`git diff-tree --no-commit-id --name-only -r <commit>`). This list alone decides "has code".
2. Worktree has uncommitted changes: as today, print `not landed <ID>: uncommitted changes` and keep everything.
3. No code commits: land the branch as today.
4. Code commits:
   1. Add a note with `Repo(worktree, config).edit(<ID>, Edit(note=..., skip_verdicts=True, skip_current_version=True))`, which commits: `Branch removed on return to planning. Earlier work, oldest first (git cherry-pick if useful):` and the full hashes, one per line.
   2. Under `locks.landing_lock`, in the main checkout: if the ticket's path has uncommitted changes, or its committed content differs from the merge base of `main` and the branch, raise `ChittyError` naming the path; the caller prints `not landed <ID>: <error>` and the branch and worktree stay. Otherwise write `git show HEAD:<ticket path>` from the worktree there and commit only that path with `git.commit`, message `chitty: return <ID> to planning`. Other ticket files changed on the branch are dropped: planning happens on `main`, and the hashes keep them.
   3. Remove the worktree with `git.remove_worktree`, then delete the branch with a new `git.force_delete_branch` (`git branch -D`; `git.delete_branch` refuses unmerged branches). A failure raises `ChittyError`.

Update the text that says a return keeps the branch: `src/chitty/roles/review.md` (the `to-plan` bullet: under `chitty run` the runner returns the ticket to `main` and removes the branch, keeping code commits as hashes in a note) and `docs/plan/pipeline-and-feedback.md` (the same rule).

## Acceptance Criteria

- [ ] Rewrite `tests/test_run_return_to_planning.py`, keeping both test names (worker and reviewer return): invert the assertions that the branch, worktree and `work.txt` are kept, and delete the tail that edits the ticket in the worktree. Before `chitty run --ticket TASK-1`, record `git rev-parse task-1` after the `partial implementation` commit (`main` does not move, so the runner's rebase keeps that hash). After the run: stdout is unchanged; `main`'s TASK-1 has status `to-plan` and no owner, and its notes hold the session's note and the `Earlier work` note containing that hash; `git cat-file -e <hash>` succeeds; `git diff --name-only <main before>..main` lists only TASK-1's file; `refs/heads/task-1` does not exist and the worktree directory is gone; `chitty next` exits 3.
- [ ] In `tests/test_run_lands_ticket_only_branch.py`, `test_code_change_does_not_land` becomes `test_code_change_returns_only_the_ticket`: with `COMMIT_CODE=1`, `main`'s ticket has `status: to-plan`, `Needs a decision.` and the `Earlier work` note, the committed code file is not on `main`, and `refs/heads/task-1` does not exist.
- [ ] `test_ticket_only_return_lands` and `test_dirty_worktree_reports_error_and_keeps_ticket_on_branch` in `tests/test_run_lands_ticket_only_branch.py` pass unchanged (regression tests).

## Plan

Identify code commits on returned work and review branches; preserve their hashes in a ticket note, safely copy only the ticket to main under the landing lock, and remove the old branch. Cover returns, conflicts, and regressions with tests, then update the guidance.

## Notes

### 2026-12-06T11:11:05Z quick-jade-wren

The three rewritten return tests failed against the original runner (branches remained and main stayed todo); all five focused tests pass with the change.

### 2026-12-06T11:19:55Z tidy-ochre-stoat

Reviewed: The return path, cleanup and guidance match the ticket; make check passed.
1: pass - Both return tests pass; with their changes applied to the merge base and PYTHONPATH set to its src, pytest failed both because the worktree remained.
2: pass - The code-return test passes; the same merge-base run failed because main remained todo.
3: pass - Both unchanged regression tests passed in the focused pytest run.

## Summary

Work and review returns now preserve code commit hashes in the ticket, copy only that ticket to main under locks, and remove the old worktree and branch. Updated guidance and return tests. make check and make test passed; the three changed bug tests failed before the fix.

## History

- 2026-12-06T11:01:16Z witty-silver-jay → cold-read
- 2026-12-06T11:02:05Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T11:04:00Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T11:05:42Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T11:05:51Z witty-silver-jay cold-read → todo
- 2026-12-06T11:05:57Z witty-silver-jay: renumbered from TASK-F7MPCJ
- 2026-12-06T11:06:46Z quick-jade-wren todo → doing
- 2026-12-06T11:09:02Z quick-jade-wren: wrote the plan
- 2026-12-06T11:11:05Z quick-jade-wren: changed notes
- 2026-12-06T11:13:31Z quick-jade-wren: changed summary
- 2026-12-06T11:15:27Z quick-jade-wren: changed owner
- 2026-12-06T11:15:27Z quick-jade-wren doing → review
- 2026-12-06T11:19:55Z tidy-ochre-stoat: changed notes
- 2026-12-06T11:19:55Z tidy-ochre-stoat review → done
