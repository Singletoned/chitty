---
title: Apply `fix` repairs to the ticket a `plan/` branch edit just wrote
status: done
labels:
  - bug
created: 2026-11-26
moved_from: TASK-TXZ3TW
---

## Description

Seen 2026-11-26 and 2026-11-27: on a `plan/` branch, `fix` (`src/chitty/check.py`) never repairs the ticket an edit just wrote. `Repo._commit` (`src/chitty/store.py`) runs `fix` on the written files when `autoformat` or `autocommit` is set, and `fix` skips its safe repairs for any ticket whose `repo.source_of(task_id)` is not the working tree; on a `plan/` branch a numbered ticket's source is `main`. So a lower-case `depends_on` or `parent` ID makes the edit fail (`depends_on 'task-3' must be upper-case`) instead of being upper-cased, and moves to `cold-read` or `todo` print a misleading `warning: skipped: read from main`.

On a planning branch the working-tree file is the draft: `find_for_show` reads it and `edit_planning` writes it (`Repo.planning_branch()` is not `None`). Fix: in `fix`, when `repo.planning_branch()` is not `None` and the path is one of the given `paths`, do not skip it for its source. Full scans (no `paths`) and every other branch keep today's skip, so `chitty fix` never rewrites tickets the branch is not planning.

Test, in `tests/test_fix_sources.py` (its `ticket` helper writes a lower-case `depends_on: [task-3]`): with `autocommit = true`, commit numbered `TASK-5` with that defect on `main`, check out `plan/x`, and run `chitty edit TASK-5 --note x`. It succeeds, and the committed `TASK-5` file has `TASK-3`. Today the edit fails.

No property: the rule covers a small fixed set (planning branch or not, path given or not), and the existing tests cover the other cases.

Out of scope: the rename repair. An edit already writes the file under its title, so `fix` never renames it here; `_commit` committing only the original paths after a rename is the same on `main`.

## Acceptance Criteria

- [x] The new test in `tests/test_fix_sources.py` passes, and fails before the change (record both runs in a note)
- [x] Regression tests: the existing `tests/test_fix_sources.py` tests (full `chitty fix` scans and `task-<n>` branches still skip) and `tests/test_planning_worktrees.py` pass; `make check` passes

## Plan

Add a failing planning-branch edit regression test, then allow explicit planning draft paths through fix source filtering. Run focused tests and make check, format and commit, and hand off for review.

## Notes

Before fix: `.venv/bin/pytest -q tests/test_fix_sources.py::TestFixSources::test_planning_edit_repairs_and_commits_draft` failed: edit rejected `depends_on 'task-3' must be upper-case`.

Decided: replace the planning worktree test expectation for a generic warning with an assertion that the misleading skipped warning is absent, because the fix intentionally removes that warning.

After fix: `.venv/bin/pytest -q tests/test_fix_sources.py tests/test_planning_worktrees.py` passed (18 tests, 8 subtests); `make check` passed (1341 tests, 705 subtests).

Reviewed: planning draft repairs and source filtering verified.
1: pass - `.venv/bin/pytest -q tests/test_fix_sources.py tests/test_planning_worktrees.py` passed; the new test applied to the merge-base failed with `depends_on 'task-3' must be upper-case` using `pytest -q tests/test_fix_sources.py::TestFixSources::test_planning_edit_repairs_and_commits_draft`.
2: pass - focused tests passed (18 tests, 10 subtests); `make check` passed (1348 tests, 707 subtests).

## Summary

Explicit planning-branch draft paths now receive safe repairs before validation and autocommit. Added an edit regression and updated the planning warning assertion. Focused tests and make check pass.

## History

- 2026-11-26T17:47:42Z calm-ochre-quail → backlog
- 2026-11-26T20:30:10Z intrepid-russet-falcon: renumbered from TASK-TXZ3TW
- 2026-11-27T10:36:39Z mellow-umber-urchin backlog → planning
- 2026-11-27T10:36:55Z mellow-umber-urchin: replaced notes; changed title, description, acceptance criteria
- 2026-11-27T10:37:13Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:38:49Z mellow-umber-urchin: changed description
- 2026-11-27T10:38:49Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:39:06Z mellow-umber-urchin planning → todo
- 2026-11-27T11:27:05Z vivid-ebony-eel todo → doing
- 2026-11-27T11:31:16Z vivid-ebony-eel: wrote the plan
- 2026-11-27T11:31:45Z vivid-ebony-eel: changed notes
- 2026-11-27T11:32:24Z vivid-ebony-eel: changed notes
- 2026-11-27T11:37:06Z vivid-ebony-eel: changed notes
- 2026-11-27T11:37:08Z vivid-ebony-eel: changed summary; ticked acceptance criteria
- 2026-11-27T11:41:04Z vivid-ebony-eel doing → review
- 2026-11-27T11:52:05Z honest-hazel-urchin: changed notes
- 2026-11-27T11:52:05Z honest-hazel-urchin review → done
