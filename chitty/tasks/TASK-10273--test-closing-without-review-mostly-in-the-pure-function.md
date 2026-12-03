---
title: Test closing without review mostly in the pure function
status: todo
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

- [ ] `mkdir -p tmp; rm -f tmp/trace; GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_edit_human.py && grep -c 'trace: built-in: git' tmp/trace` passes and prints under 3000 (6416 on 2026-12-03 without the change).
- [ ] In `src/chitty/store.py`, replacing any one of `human`, `untestable`, `has_note` and `has_summary` in the `direct_done_refusal` call by `True`, or by `False`, makes `tests/test_edit_human.py` fail (eight trial edits, not committed; list the failing test for each in a note).
- [ ] `tests/test_check_edit.py::test_direct_done_refusal_matrix` checks 16 combinations for each status except `review` and `done`, and fails if `direct_done_refusal` lets a `cold-read` ticket through.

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
