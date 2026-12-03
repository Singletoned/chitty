---
title: Test closing without review mostly in the pure function
status: done
labels:
  - epic:TASK-10152
created: 2026-12-03
moved_from: TASK-V4VC82
---

## Description

Four tests in `tests/test_edit_human.py` run 56 combinations of one rule, when a person may close a ticket without review, through `chitty add` and `chitty edit` in a real Git repository. Their median times in the 30 newest `check` reports on 2026-12-03 total 107 s of 1,605 s for the suite, and `test_error_to_done_matrix` (54 s) is the slowest test. The rule is already a pure function, `direct_done_refusal` in `src/chitty/store.py`, with a fast test in `tests/test_check_edit.py`.

- Delete `test_error_to_done_matrix`, `test_human_direct_done_from_planning_statuses`, `test_human_direct_done_for_untestable` and `test_human_summary_does_not_bypass_review_for_other_statuses`.
- Add `tests/test_edit_human.py::test_direct_done_cases`: a few cases, as subtests, showing that `chitty edit` passes the right arguments to `direct_done_refusal`. Cases: `error` as a human with a note (done, `human error → done` in history), as a human without a note, and as an agent with a note; `planning` as a human with `--summary` (done, `human planning → done` in history), with a whitespace-only `--summary`, and with only a summary set by an earlier edit; `todo` with a summary as a human, labelled `untestable` (done) and unlabelled. Assert the refusal message in the output of each refused edit, and that it kept its status.
- Change `tests/test_check_edit.py::test_direct_done_refusal_matrix` from generated examples to a plain loop over every status except `review` and `done`, and every combination of the four booleans (16), so no case depends on luck. This is a small fixed set, so a property adds nothing.

Keep the other tests in the file. Out of scope: changes to `src/`.

## Acceptance Criteria

- [x] `mkdir -p tmp; rm -f tmp/trace; GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_edit_human.py && grep -c 'trace: built-in: git' tmp/trace` passes and prints under 3000 (6416 on 2026-12-03 without the change).
- [x] In `src/chitty/store.py`, replacing any one of `human`, `untestable`, `has_note` and `has_summary` in the `direct_done_refusal` call by `True`, or by `False`, makes `tests/test_edit_human.py` fail (eight trial edits, not committed; list the failing test for each in a note).
- [x] `tests/test_check_edit.py::test_direct_done_refusal_matrix` checks 16 combinations for each status except `review` and `done`, and fails if `direct_done_refusal` lets a `cold-read` ticket through.

## Plan

Replace the expensive CLI matrices with eight focused subtests and exhaustively loop over the pure rule. Verify Git trace count and mutation-test each call argument plus cold-read, then format, check, commit and hand off.

## Notes

### 2026-12-03T15:08:19Z eager-ebony-puffin

Mutation trials: replacing each direct-done call argument human, untestable, has_note and has_summary with True and with False (eight trials) failed tests/test_edit_human.py::test_direct_done_cases in every case. For human=False and has_note=True, test_error_to_done_rejects_whitespace_note also failed. Forcing cold-read through the pure rule failed test_direct_done_refusal_matrix. All mutations were reverted.

### 2026-12-03T15:15:45Z golden-coral-yellowhammer

Reviewed: Exhaustive rule and focused CLI coverage verified.
1: pass - GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_edit_human.py passed; grep counted 1519 Git commands.
2: pass - In a temporary worktree, each True/False mutation of human, untestable, has_note and has_summary failed test_direct_done_cases. human=False and has_note=True also failed test_error_to_done_rejects_whitespace_note.
3: pass - The loop covers all 16 flag combinations for each eligible status; pytest tests/test_check_edit.py::test_direct_done_refusal_matrix passed, and forcing cold-read through failed that test. make check passed.

## Summary

Replaced expensive CLI matrices with eight focused cases and exhaustively tested the pure rule. Git trace: 1519 commands; all eight argument mutations and the cold-read mutation were caught. make check passed.

## History

- 2026-12-03T12:35:09Z plan-loop → planning
- 2026-12-03T12:35:28Z plan-loop: changed description
- 2026-12-03T12:35:35Z plan-loop planning → cold-read
- 2026-12-03T12:41:07Z plan-loop: changed description
- 2026-12-03T12:41:07Z plan-loop cold-read → planning
- 2026-12-03T12:41:21Z plan-loop: changed acceptance criteria
- 2026-12-03T12:43:08Z plan-loop planning → cold-read
- 2026-12-03T12:43:10Z plan-loop cold-read → to-approve
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-V4VC82
- 2026-12-03T14:30:49Z human: changed owner
- 2026-12-03T14:30:49Z human to-approve → todo
- 2026-12-03T15:03:59Z eager-ebony-puffin todo → doing
- 2026-12-03T15:06:03Z eager-ebony-puffin: wrote the plan
- 2026-12-03T15:08:19Z eager-ebony-puffin: changed notes
- 2026-12-03T15:08:42Z eager-ebony-puffin: changed summary
- 2026-12-03T15:10:22Z eager-ebony-puffin doing → review
- 2026-12-03T15:15:45Z golden-coral-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-03T15:15:45Z golden-coral-yellowhammer review → done
