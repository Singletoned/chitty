---
title: "Note duplicates in `chitty check`: report a merge's repeated references"
status: done
labels:
  - epic:TASK-10150
depends_on:
  - TASK-73
created: 2026-12-01
moved_from: TASK-G5T5X2
---

## Description

`TASK-73` makes each note's heading (`### <timestamp> <actor>`) its reference, and refuses a duplicate when writing. A Git merge of two branches that both added notes can still leave two notes with the same reference in one ticket, which would make a citation ambiguous. `chitty check` should report this.

In `check()` in `src/chitty/check.py`, next to the other per-task problems, add an error-level `Problem` for each reference that `Task.note_references()` (added by `TASK-73`) returns more than once, naming the reference. Error level matches the duplicate-ID check: the file is ambiguous until a person fixes it.

Out of scope: `chitty fix` repairs nothing here; a person chooses which note to rename.

## Acceptance Criteria

- [x] A test in `tests/test_check.py` (`TestCheck`) writes a ticket file directly (as `test_reports_every_problem` does, since `chitty edit` refuses duplicates) whose Notes hold two `### 2026-11-01T14:32:05Z peach-fox` headings, and shows `chitty check` reports an error whose message contains `2026-11-01T14:32:05Z peach-fox`.

## Plan

Count note references during per-task validation and report each repeated reference once as an error. Add a direct-file test for duplicates and verify fix leaves them untouched.

## Notes

### 2026-12-01T18:39:50Z able-yellow-toad

The duplicate-note test fails before the fix: check returns zero problems instead of one.

### 2026-12-01T18:49:38Z tidy-teal-kestrel

Reviewed: duplicate references are reported once as errors and left unchanged by fix.
1: pass - `make check` passed (1509 tests); applying the new test to merge base `17dccd951` and running `pytest tests/test_check.py::TestCheck::test_reports_duplicate_note_references_without_repairing -q` failed with `AssertionError: 0 != 1` before the implementation.

## Summary

Checks report each repeated note reference once as an error; fix leaves notes unchanged. The new test failed before the change and passes afterward. make check passed.

## History

- 2026-12-01T14:30:31Z plan-loop → planning
- 2026-12-01T14:30:38Z plan-loop planning → cold-read
- 2026-12-01T14:31:12Z plan-loop: changed acceptance criteria
- 2026-12-01T14:31:12Z plan-loop cold-read → planning
- 2026-12-01T14:33:24Z plan-loop planning → to-approve
- 2026-12-01T14:33:26Z plan-loop: renumbered from TASK-G5T5X2
- 2026-12-01T16:25:43Z human: changed owner
- 2026-12-01T16:25:43Z human to-approve → todo
- 2026-12-01T18:37:16Z able-yellow-toad todo → doing
- 2026-12-01T18:39:38Z able-yellow-toad: wrote the plan
- 2026-12-01T18:39:50Z able-yellow-toad: changed notes
- 2026-12-01T18:42:09Z able-yellow-toad: changed summary; ticked acceptance criteria
- 2026-12-01T18:44:08Z able-yellow-toad doing → review
- 2026-12-01T18:49:38Z tidy-teal-kestrel: changed notes
- 2026-12-01T18:49:38Z tidy-teal-kestrel review → done
