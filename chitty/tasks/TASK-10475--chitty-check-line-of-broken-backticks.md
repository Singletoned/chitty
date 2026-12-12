---
title: '`chitty check`: line of broken backticks'
status: todo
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

- [ ] Extend the Hypothesis property test `tests/test_check.py::test_code_span_problems_property`: for generated fields of several paragraphs separated by blank lines, an unpaired backtick or a code span starting inside a word, put in one paragraph, gives problems that each end `on line N`, where N is that paragraph's first line. Add an example where the problem is in a list item's second paragraph.
- [ ] Regression tests: `tests/test_check.py::test_errors_for_broken_code_spans` and `tests/test_check.py::test_archived_broken_code_spans_warn`.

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
