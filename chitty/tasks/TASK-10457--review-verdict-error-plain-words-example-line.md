---
title: 'Review verdict error: plain words, example line'
status: done
priority: high
difficulty: low
created: 2026-12-11
moved_from: TASK-DTE83Z
---

## Description

When a review note lacks verdict lines, `_validate_review_verdict` in `src/chitty/store.py` prints a regular expression: `review verdict lines must match ^(\d+): (pass|fail) - (\S.*)$; missing 1. Give each criterion one such line in the note`. Echonomicon's owner hit this on 2026-12-09 and filed the error itself as a complaint. A person cannot read a regular expression, and the message does not show which of their lines were wrong.

Change the message only; the accepted format stays `VERDICT_LINE_RE`. The new message:
- names the problems in words (missing, duplicated, out-of-range criterion numbers), as now;
- shows one example line, `1: pass - <evidence>`, and says to write one such line per criterion, numbered 1 to the ticket's criterion count;
- quotes each near miss: a note line matching `^\s*([-*] )?\d+\b` that does not match `VERDICT_LINE_RE`. So `- 1. pass` and `  2 pass` are near misses; `123abc` and `Ran 3 tests` are not.

Update the test in `tests/test_review_merge.py` that asserts the old text.

Out of scope: accepting other verdict formats.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_store.py::test_verdict_error_reports_numbers_and_near_misses`, moving a ticket from `review` to `done` with `pass` verdicts only: for generated criterion counts (1 to 5) and notes made of valid `pass` verdict lines (any numbers, including duplicates and out-of-range) plus near-miss lines (each form above), a note whose valid lines are not exactly one per criterion is refused with a message that names exactly the missing, duplicated and out-of-range numbers, quotes every near-miss line, contains `1: pass -`, and does not contain `^(`. A note whose valid lines are exactly one per criterion is accepted, whatever near misses it also holds.

## Plan

Add a property test covering verdict number diagnostics and near misses, confirm it fails against the current message, then improve only the error text and update the existing CLI assertion. Run formatting, checks and tests.

## Notes

### 2026-12-11T10:12:05Z open-bronze-marten

The new property test fails against the original implementation: near misses are absent and the example line is missing.

### 2026-12-11T10:24:57Z vivid-ochre-adder

Reviewed: Verdict diagnostics meet the requested format.
1: pass - make check and make test passed; the property test failed against the merge base on missing example and unquoted near miss.

## Summary

Review verdict errors now identify number problems, give an example and quote malformed verdict-like lines without changing accepted formats. Added a property test and updated CLI assertions; make check and make test pass.

## History

- 2026-12-11T09:39:33Z youthful-russet-wren → backlog
- 2026-12-11T09:39:34Z youthful-russet-wren: changed notes
- 2026-12-11T09:42:41Z youthful-russet-wren backlog → planning
- 2026-12-11T09:42:54Z youthful-russet-wren: replaced notes; changed title, priority, difficulty, description, acceptance criteria
- 2026-12-11T09:44:30Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:44:52Z youthful-russet-wren: cold read
- 2026-12-11T09:44:56Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:46:54Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:47:13Z youthful-russet-wren: cold read
- 2026-12-11T09:47:16Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:47:33Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T09:48:13Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:48:40Z youthful-russet-wren: cold read
- 2026-12-11T09:48:42Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:48:49Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T09:48:52Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:49:12Z youthful-russet-wren: cold read
- 2026-12-11T09:49:15Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:49:32Z youthful-russet-wren planning → todo
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-DTE83Z
- 2026-12-11T10:08:46Z open-bronze-marten todo → doing
- 2026-12-11T10:11:02Z open-bronze-marten: ran work with agent_command
- 2026-12-11T10:11:16Z open-bronze-marten: wrote the plan
- 2026-12-11T10:12:05Z open-bronze-marten: changed notes
- 2026-12-11T10:16:46Z open-bronze-marten: changed summary
- 2026-12-11T10:18:46Z open-bronze-marten: changed owner
- 2026-12-11T10:18:46Z open-bronze-marten doing → review
- 2026-12-11T10:21:59Z vivid-ochre-adder: ran review with agent_command
- 2026-12-11T10:24:57Z vivid-ochre-adder: changed notes; ticked acceptance criteria
- 2026-12-11T10:24:57Z vivid-ochre-adder review → done
