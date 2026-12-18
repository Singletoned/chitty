---
title: 'Sections list error: name the bad line'
status: done
labels:
  - bug
created: 2026-12-17
moved_from: TASK-ZWGJCR
---

## Description

A `--sections-file` whose `## Acceptance Criteria` or `## Questions` section has a line that is not a one-line list item fails with only "`## Acceptance Criteria` may only contain one-line list items". It does not say which line, so the writer has to guess. An agent planning TASK-10517 guessed wrong: it blamed the missing `[ ]` checkbox, but numbered items without a checkbox are already accepted. The likely cause was a long criterion wrapped onto an indented second line.

Change `parse_sections_file` in `src/chitty/model.py` so that this error starts `line <N>:` (as other sections-file errors from `_split_sections` already do), with N the line's 1-based number in the whole input, counting any blank lines that are trimmed, and shows the line as Python `repr` gives it, without its line ending. Keep the words "may only contain one-line list items" so callers and the existing test still match.

Also accept the other CommonMark list markers, `+ ` and `<number>) `, alongside `- `, `* ` and `<number>. `, in both list sections. They are valid Markdown and the task-file parser (`LIST_MARKER_RE`) already knows them, so refusing them is a parser gap, not bad input.

Out of scope: accepting wrapped (multi-line) items; changing how task files (not sections files) are parsed; the existing checkbox rules (criteria drop `[ ] `, questions keep it as text).

Regression tests: `tests/test_sections_file.py`.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_sections_file.py::test_list_item_error_names_line`: for generated sections files, with blank lines before the first heading and inside the list section, where `## Acceptance Criteria` or `## Questions` holds valid items and then one bad line at a varying position, possibly after other sections, `parse_sections_file` raises `TaskError` whose message starts `line <N>:` with N the bad line's 1-based number in the input, and contains `repr` of that line without its line ending. Bad lines: an indented continuation, a bare paragraph line, a numbered marker with no text (`3.`), or in criteria `- [ ]` with no text.
- [x] Extend `tests/test_sections_file.py::test_criteria_checkbox_prefix` so its markers include `+ ` and `<number>) `: plain and `[ ]` criteria with those markers parse the same as with `- `, and `## Questions` items with those markers parse to the same questions as with `- `.

## Plan

Preserve original line positions while processing sections, report invalid list lines with their number and repr, and accept all requested markers. Add property coverage and verify it fails before the fix, then run formatting and checks.

## Notes

### 2026-12-18T00:46:15Z zesty-ginger-ibis

Before the fix, both focused tests failed: the error omitted line 2 for an indented continuation, and the parser rejected + checkbox items.

### 2026-12-18T01:00:33Z upbeat-jade-vole

Reviewed: implementation and complete diff checked; make check and make test passed (2108 tests, 769 subtests).
1: pass - test_list_item_error_names_line exercises original line numbers and repr for both list sections, varying blank lines, prior sections, invalid lines and line endings; regression test passes in make test.
2: pass - test_criteria_checkbox_prefix exercises plus and numbered-parenthesis markers for plain and unchecked criteria and questions; regression test passes in make test.

## Summary

Sections-file list errors now identify the original line and its repr; criteria and questions also accept plus and numbered parenthesis markers. Property tests failed before the fix and pass afterward; make check and make test pass.

## History

- 2026-12-17T20:20:56Z able-zinc-jay → backlog
- 2026-12-17T20:20:57Z able-zinc-jay: changed notes
- 2026-12-17T20:22:24Z able-zinc-jay: changed labels
- 2026-12-17T20:22:27Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-ZWGJCR
- 2026-12-17T20:30:24Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:55:10Z plan-loop: changed owner
- 2026-12-17T21:55:10Z plan-loop to-plan → planning
- 2026-12-17T21:56:21Z plan-loop: changed title, description, acceptance criteria
- 2026-12-17T21:56:32Z plan-loop planning → cold-read
- 2026-12-17T21:57:01Z plan-loop: cold read
- 2026-12-17T21:57:10Z plan-loop cold-read → planning
- 2026-12-17T21:57:29Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:57:40Z plan-loop planning → cold-read
- 2026-12-17T21:58:21Z plan-loop: cold read
- 2026-12-17T21:58:26Z plan-loop cold-read → planning
- 2026-12-17T21:58:41Z plan-loop: changed acceptance criteria
- 2026-12-17T21:58:51Z plan-loop planning → cold-read
- 2026-12-17T21:59:22Z plan-loop: cold read
- 2026-12-17T21:59:31Z plan-loop cold-read → planning
- 2026-12-17T21:59:47Z plan-loop: changed acceptance criteria
- 2026-12-17T21:59:56Z plan-loop planning → cold-read
- 2026-12-17T22:00:23Z plan-loop: cold read
- 2026-12-17T22:00:32Z plan-loop cold-read → planning
- 2026-12-17T22:00:44Z plan-loop: replaced notes
- 2026-12-17T22:00:44Z plan-loop planning → to-approve
- 2026-12-17T22:01:08Z plan-loop: changed owner
- 2026-12-17T23:16:36Z human to-approve → todo
- 2026-12-18T00:42:22Z zesty-ginger-ibis todo → doing
- 2026-12-18T00:45:09Z zesty-ginger-ibis: ran work with agent_command
- 2026-12-18T00:45:23Z zesty-ginger-ibis: wrote the plan
- 2026-12-18T00:46:15Z zesty-ginger-ibis: changed notes
- 2026-12-18T00:51:57Z zesty-ginger-ibis: changed owner, summary
- 2026-12-18T00:51:57Z zesty-ginger-ibis doing → review
- 2026-12-18T00:56:59Z upbeat-jade-vole: ran review with agent_command
- 2026-12-18T01:00:33Z upbeat-jade-vole: changed notes; ticked acceptance criteria
- 2026-12-18T01:00:33Z upbeat-jade-vole review → done
