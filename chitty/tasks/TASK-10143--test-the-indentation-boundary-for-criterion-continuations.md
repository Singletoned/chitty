---
title: Test the indentation boundary for criterion continuations
status: done
difficulty: low
created: 2026-11-29
moved_from: TASK-MES5G9
---

## Description

The task format allows a criterion to continue on an indented line. A mutation in `_parse_criteria` in `src/chitty/model.py` checked the second character instead of the first and survived the focused tests. It rejects a continuation with exactly one space before its first word, which the original accepts.

Add a test through `model.parse` in `tests/test_model.py`. Leave parser behavior and the separate Questions format alone. Verify the new test fails with `line[0]` replaced by `line[1]` in the `_parse_criteria` indentation check, then restore the code.

## Acceptance Criteria

- [x] In `tests/test_model.py::TestParse::test_criterion_continuation_indentation`, a Hypothesis property varies continuation indentation (spaces or tabs) and nonempty single-line paragraph text with no leading whitespace or list marker. Positive indentation appends the text to the preceding criterion; at column zero the parser raises `TaskError`. Always exercise a single space followed by text. That case kills `x__parse_criteria__mutmut_35`.

## Plan

Add a property test for indented and unindented criterion continuations with an explicit single-space example. Run it against the specified mutation and restored parser, then format and run the project checks.

## Notes

Reviewed: The property covers both indentation outcomes and an explicit single-space continuation.
1: pass - `make check` passed (1466 tests). In a temporary worktree, changing `_parse_criteria` from `line[0]` to `line[1]` made `python -m pytest -q tests/test_model.py::TestParse::test_criterion_continuation_indentation` fail with `TaskError` on the explicit `indentation=' ', text='text'` example; the worktree was removed.

## Summary

Added a Hypothesis property covering criterion continuation indentation, including an explicit single-space example. The focused test failed against the requested line[1] mutation and passed after restoration; make check passed.

## History

- 2026-11-29T09:09:12Z honest-bronze-crane → planning
- 2026-11-29T09:09:20Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:10:10Z honest-bronze-crane: changed acceptance criteria
- 2026-11-29T09:10:10Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:10:48Z honest-bronze-crane: renumbered from TASK-MES5G9
- 2026-11-29T14:08:52Z brisk-silver-gannet todo → doing
- 2026-11-29T14:11:05Z brisk-silver-gannet: wrote the plan
- 2026-11-29T14:13:28Z brisk-silver-gannet: changed summary; ticked acceptance criteria
- 2026-11-29T14:15:26Z brisk-silver-gannet doing → review
- 2026-11-29T14:20:56Z daring-bronze-vole: changed notes
- 2026-11-29T14:20:56Z daring-bronze-vole review → done
