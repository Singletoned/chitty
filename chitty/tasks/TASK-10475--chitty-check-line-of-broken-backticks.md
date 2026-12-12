---
title: '`chitty check`: line of broken backticks'
status: done
labels:
  - epic:ticket-reading
priority: medium
created: 2026-12-12
moved_from: TASK-ZSDBA9
---

## Description

`chitty check` reports `Description has broken backticks: unpaired backtick; check the pairs` but not where. In a long field, agents run `grep -n` on the ticket file to find it.

In `code_span_problems` in `src/chitty/check.py`, end each problem with `on line N`. N is the 1-based line, within the field, where the inline token holding the problem starts (its markdown-it `map`). For a list item's second paragraph, that is the paragraph's own first line, not the item's. The `Problem` message keeps its current start and end.

Out of scope: line numbers for other `chitty check` problems, and lines within the ticket file.

## Acceptance Criteria

- [x] Extend the Hypothesis property test `tests/test_check.py::test_code_span_problems_property`: for generated fields of several paragraphs separated by blank lines, an unpaired backtick or a code span starting inside a word, put in one paragraph, gives problems that each end `on line N`, where N is that paragraph's first line. Add an example where the problem is in a list item's second paragraph.
- [x] Regression tests: `tests/test_check.py::test_errors_for_broken_code_spans` and `tests/test_check.py::test_archived_broken_code_spans_warn`.

## Plan

Extend the property test with generated multi-paragraph fields and a list continuation example, verify the new assertions fail, then attach each inline token start line to its diagnostics and run checks and tests.

## Notes

### 2026-12-12T18:32:33Z upbeat-ginger-newt

Before the fix, both new tests failed: the generated paragraph diagnostic lacked its line and the list second-paragraph diagnostic was unpaired backtick instead of unpaired backtick on line 3.

### 2026-12-12T18:44:42Z calm-silver-puffin

Reviewed: implementation reports the inline token start line and preserves diagnostic wording.
1: pass - make test passes the generated property and list continuation example. With branch tests applied to the merge base and PYTHONPATH=src, pytest reports both fail because the line is absent; a separate base assertion for a span inside a word also fails with the old message.
2: pass - make test passes both named regression tests; 1990 tests passed. make check passes.

## Summary

Broken backtick diagnostics now include the inline paragraph start line within the field, including list continuation paragraphs. Added generated multi-paragraph coverage and a list example; focused regression tests, make check and make test pass.

## History

- 2026-12-12T10:54:15Z plan-loop → planning
- 2026-12-12T10:54:22Z plan-loop planning → cold-read
- 2026-12-12T10:54:44Z plan-loop: cold read
- 2026-12-12T10:54:45Z plan-loop cold-read → planning
- 2026-12-12T10:55:00Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:55:04Z plan-loop planning → cold-read
- 2026-12-12T10:55:21Z plan-loop: cold read
- 2026-12-12T10:55:22Z plan-loop cold-read → planning
- 2026-12-12T10:55:47Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:55:48Z plan-loop planning → cold-read
- 2026-12-12T10:56:08Z plan-loop: cold read
- 2026-12-12T10:56:09Z plan-loop cold-read → planning
- 2026-12-12T10:57:05Z plan-loop planning → to-approve
- 2026-12-12T10:57:09Z plan-loop: renumbered from TASK-ZSDBA9
- 2026-12-12T11:15:14Z human to-approve → todo
- 2026-12-12T17:05:51Z lively-bronze-quail: changed owner
- 2026-12-12T18:29:35Z upbeat-ginger-newt todo → doing
- 2026-12-12T18:32:02Z upbeat-ginger-newt: ran work with agent_command
- 2026-12-12T18:32:17Z upbeat-ginger-newt: wrote the plan
- 2026-12-12T18:32:33Z upbeat-ginger-newt: changed notes
- 2026-12-12T18:35:18Z upbeat-ginger-newt: changed summary
- 2026-12-12T18:37:41Z upbeat-ginger-newt: changed owner
- 2026-12-12T18:37:41Z upbeat-ginger-newt doing → review
- 2026-12-12T18:41:13Z calm-silver-puffin: ran review with agent_command
- 2026-12-12T18:44:42Z calm-silver-puffin: changed notes; ticked acceptance criteria
- 2026-12-12T18:44:42Z calm-silver-puffin review → done
