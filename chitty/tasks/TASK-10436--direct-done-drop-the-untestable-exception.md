---
title: 'Direct done: drop the `untestable` exception'
status: done
labels:
  - epic:owner-labels
  - needs-minor
created: 2026-12-07
moved_from: TASK-QANJEN
---

## Description

A person can close a `todo` or `doing` ticket labelled `untestable` straight to `done` with `chitty edit -s done --human --summary "<reason>"`, skipping review. This is a rule hard-coded to one label. Remove it: an `untestable` ticket goes through `review` like any other.

- `src/chitty/store.py`: remove `HUMAN_DONE_UNTESTABLE_STATUSES` (line 154), the `untestable` parameter and the `untestable_direct` branches of `direct_done_refusal` (line 157; keep `retry_landing`), and the `untestable=` argument where it is called (near line 1490).
- `tests/test_edit_human.py::test_direct_done_cases`: change the case `("todo", True, None, ["--human", "--summary", "Fixed."], None)` to expect the refusal `setting status done requires -s review first`, and drop the `untestable` column. In `tests/test_check_edit.py::test_direct_done_refusal_matrix` (lines 80-110), drop the `untestable` draw, argument and clause.
- Delete the sentence describing this shortcut in `docs/plan/pipeline-and-feedback.md` (lines 18-19). No guide describes it.

Out of scope: other ways to reach `done` (`error`, `planning` and the other statuses in `HUMAN_DONE_SUMMARY_STATUSES` keep their rules).

## Acceptance Criteria

- [x] `tests/test_edit_human.py::test_direct_done_cases`: `chitty edit -s done --human --summary "Fixed."` on a `todo` ticket labelled `untestable` is refused with `setting status done requires -s review first`.

## Plan

Update the direct-done regression case and verify it fails, remove the label-specific exception while retaining landing retries, simplify the matrix, and update the design note. Run formatting and checks before handoff.

## Notes

### 2026-12-07T22:34:53Z brisk-russet-dormouse

Before the fix, the direct-done regression failed because the labelled todo ticket was accepted instead of refused. After the fix, make check and make test pass.

### 2026-12-07T22:43:04Z witty-dusky-puffin

Reviewed: direct-done exception removed; other direct-done and landing retry rules retained.
1: pass - `make check` and `make test` pass (1794 tests); with the changed test applied to the merge base, `.venv/bin/python -m pytest tests/test_edit_human.py::test_direct_done_cases -q` fails because the labelled ticket is accepted (exit 0 instead of 1).

## Summary

Removed the untestable direct-done shortcut; labelled tickets now require review. Preserved other direct-done and landing-retry rules, updated tests and the pipeline note. make check and make test pass.

## History

- 2026-12-07T21:38:31Z plucky-ebony-falcon → planning
- 2026-12-07T21:39:22Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:15Z plucky-ebony-falcon: changed description
- 2026-12-07T21:40:15Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:41:03Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-QANJEN
- 2026-12-07T22:29:02Z brisk-russet-dormouse todo → doing
- 2026-12-07T22:31:23Z brisk-russet-dormouse: wrote the plan
- 2026-12-07T22:34:53Z brisk-russet-dormouse: changed notes
- 2026-12-07T22:34:55Z brisk-russet-dormouse: changed summary
- 2026-12-07T22:37:00Z brisk-russet-dormouse: changed owner
- 2026-12-07T22:37:00Z brisk-russet-dormouse doing → review
- 2026-12-07T22:43:04Z witty-dusky-puffin: changed notes; ticked acceptance criteria
- 2026-12-07T22:43:04Z witty-dusky-puffin review → done
