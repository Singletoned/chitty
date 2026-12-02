---
title: Conflicted `list` fallback reads the working tree, not `main`
status: done
labels:
  - bug
  - epic:TASK-376
created: 2026-12-01
moved_from: TASK-XFV4HZ
---

## Description

`chitty list` shows a ticket whose source is in conflict (`SourceConflict`) from a fallback copy, meant to be `main`'s. In `Repo._tasks_in_location` (`src/chitty/store.py`) the fallback looks up `main` by short name (`ref = self._main_branch()`), but `_ref_ticket_files` is keyed by full ref (`refs/heads/<main>`), so it finds nothing and always uses the working tree. Off `main` that shows the checked-out branch's copy instead.

Move the fallback into a helper `_conflict_fallback(task_id, error: SourceConflict) -> tuple[str, list[tuple[Path, str]]]`: `main`'s files under the full ref, else the working tree's (`WORKING_TREE`), else `raise error`. `_tasks_in_location` calls it; `TASK-473` will reuse it for `chitty show`.

Out of scope: `chitty show`, which still fails on a conflicted ticket (`TASK-473`).

## Acceptance Criteria

- [x] New test `tests/test_authoritative_listing.py` `TestAuthoritativeListing.test_conflict_falls_back_to_main` fails before the change: `TASK-1` changed on both a remote-only `origin/task-1` and `main` (as `test_conflict_and_isolated_allocation` sets up), then `git checkout -b task-2 <commit from setup_base>` (a ticket branch, so the checkout is not a planning branch and the conflict is raised); `list --json` gives `TASK-1` title `main` and a `conflict`. No property: one fixed lookup key; `tests/test_property_listing_conflicts.py` covers the rest
- [x] `make check` passes. Regression tests: `tests/test_property_listing_conflicts.py`, `tests/test_authoritative_listing.py`

## Plan

Add a focused listing regression on a ticket branch based on the original commit and verify it fails. Extract the conflict fallback helper using the full main ref, then run formatting and checks and hand off for review.

## Notes

### 2026-12-02T11:06:50Z intrepid-yellow-wren

Regression test failed before the fix: listing returned original rather than main on task-2.

### 2026-12-02T11:23:28Z golden-indigo-eel

Reviewed: Conflicted listings use the main copy.
1: pass - The focused test passed in make check; with its test diff applied to the merge base, PYTHONPATH=src python -m pytest tests/test_authoritative_listing.py::TestAuthoritativeListing::test_conflict_falls_back_to_main -q failed with 'original' != 'main'.
2: pass - make check passed: 1563 tests and 859 subtests, including both listing regression files.

## Summary

Conflicted listings now use main via its full ref, falling back to the working tree only when main has no copy. Added a regression test that failed before the fix; make check passed.

## History

- 2026-12-01T23:52:19Z plan-loop → planning
- 2026-12-01T23:52:27Z plan-loop: changed acceptance criteria
- 2026-12-01T23:52:27Z plan-loop planning → cold-read
- 2026-12-01T23:53:35Z plan-loop: changed acceptance criteria
- 2026-12-01T23:54:32Z plan-loop cold-read → to-approve
- 2026-12-01T23:54:37Z plan-loop: renumbered from TASK-XFV4HZ
- 2026-12-02T11:03:42Z human: changed owner
- 2026-12-02T11:03:42Z human to-approve → todo
- 2026-12-02T11:03:45Z intrepid-yellow-wren todo → doing
- 2026-12-02T11:06:30Z intrepid-yellow-wren: wrote the plan
- 2026-12-02T11:06:50Z intrepid-yellow-wren: changed notes
- 2026-12-02T11:10:52Z intrepid-yellow-wren: changed summary
- 2026-12-02T11:14:35Z intrepid-yellow-wren doing → review
- 2026-12-02T11:23:28Z golden-indigo-eel: changed notes; ticked acceptance criteria
- 2026-12-02T11:23:28Z golden-indigo-eel review → done
