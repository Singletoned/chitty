---
title: 'Direct done: drop the `untestable` exception'
status: todo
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

- [ ] `tests/test_edit_human.py::test_direct_done_cases`: `chitty edit -s done --human --summary "Fixed."` on a `todo` ticket labelled `untestable` is refused with `setting status done requires -s review first`.

## History

- 2026-12-07T21:38:31Z plucky-ebony-falcon → planning
- 2026-12-07T21:39:22Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:15Z plucky-ebony-falcon: changed description
- 2026-12-07T21:40:15Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:41:03Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-QANJEN
