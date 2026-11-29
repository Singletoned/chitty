---
title: Test ticket sections without a blank line after the heading
status: done
difficulty: low
created: 2026-11-29
moved_from: TASK-QTFCJN
---

## Description

Mutmut found two off-by-one changes in `src/chitty/model.py` that the focused tests did not catch: `parse` skipped the first description line when checking that it is nonempty; `_parse_history` skipped the first history entry during validation. Both changes can change the result when content starts immediately after its heading. The original accepts `## Description` immediately followed by a single content line, and rejects a history whose first date is invalid even if the next entry is valid.

Add tests through `model.parse` in `tests/test_model.py`; do not change the parser. To verify each test, independently change the relevant `[1:]` slice in the target function to `[2:]` and rerun the test, then restore it. Use a fixed invalid date followed by a valid date for history: position, not date variety, is what the test isolates.

## Acceptance Criteria

- [x] In `tests/test_model.py::TestParse::test_description_with_no_leading_blank`, a Hypothesis property varies valid single-line paragraph text (no heading syntax or line breaks) and the number of empty lines. Assert `model.parse(text).section("Description")` equals the paragraph. Always exercise zero empty lines; that case kills `x_parse__mutmut_80`.
- [x] In `tests/test_model.py::TestParse::test_history_validates_first_unpadded_entry`, parsing history with no blank after the heading rejects an invalid first entry followed by a valid one and accepts the corresponding valid history. This kills `x__parse_history__mutmut_12`.

## Plan

Add focused parse tests for unpadded descriptions and history, verify each against its specified slice mutation, restore the parser, then format and run checks.

## Notes

Reviewed: Both focused tests exercise the requested boundaries; `make check` passed (1468 tests).
1: pass - The property varies paragraph and padding, always including zero. In a temporary merge-base worktree, running `pytest -q tests/test_model.py::TestParse::test_description_with_no_leading_blank` with the description slice mutated to `[2:]` failed with `TaskError: '## Description' must not be empty`.
2: pass - The test accepts valid unpadded history and rejects an invalid first date. In the same worktree, running `pytest -q tests/test_model.py::TestParse::test_history_validates_first_unpadded_entry` with the history slice mutated to `[2:]` failed with `AssertionError: TaskError not raised`.

## Summary

Added focused parse tests for unpadded descriptions and history. Each test failed against its independently mutated slice and passed with the parser restored; make check passed.

## History

- 2026-11-29T09:07:02Z honest-bronze-crane → planning
- 2026-11-29T09:07:29Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:08:32Z honest-bronze-crane: changed acceptance criteria
- 2026-11-29T09:08:32Z honest-bronze-crane cold-read → planning
- 2026-11-29T09:08:35Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:09:10Z honest-bronze-crane: changed acceptance criteria
- 2026-11-29T09:09:10Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:10:48Z honest-bronze-crane: renumbered from TASK-QTFCJN
- 2026-11-29T14:23:55Z upbeat-amber-badger todo → doing
- 2026-11-29T14:26:05Z upbeat-amber-badger: wrote the plan
- 2026-11-29T14:28:36Z upbeat-amber-badger: changed summary
- 2026-11-29T14:30:32Z upbeat-amber-badger doing → review
- 2026-11-29T14:35:53Z nimble-lilac-yellowhammer: changed notes; ticked acceptance criteria
- 2026-11-29T14:35:53Z nimble-lilac-yellowhammer review → done
