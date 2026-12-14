---
title: 'Note text generator: skip indented code fences'
status: to-approve
labels:
  - bug
created: 2026-12-12
moved_from: TASK-DDKC5X
---

## Description

`make thorough` failed in `tests/test_property_sections.py::test_without_note` with `writes=[('0', ' ```')]`: `with_stamped_note` refused the note with `Notes text changed section boundaries; use ### for headings and close code fences`.

The product is right. An unclosed fence would swallow the headings after it, so refusing it is the intended contract, and the error says so. The bug is in the test generator: `NOTE_LINE` in `tests/test_property_sections.py` should produce only plain note lines, but its filter checks `text.startswith(("```", "~~~"))`. Markdown also opens a fence after up to three leading spaces, so `" ```"` and `"   ~~~"` get through. `NOTE_TEXT` and `EMBEDDED_REFERENCE` build on `NOTE_LINE`, so `test_stamped_writes` can hit the same failure. Lines with four or more leading spaces are not fences, and the product accepts them.

Change: move the `NOTE_LINE` filter into a named module-level predicate in the same file (for example `_is_plain_note_line`), use it in the filter, and make it also reject lines that open a fence after one to three leading spaces. Hypothesis rarely draws these lines, so the criterion uses fixed examples rather than a property run.

Out of scope: changing how `src/chitty/model.py` treats fences; `LINE`/`BODY`, which include fences on purpose and whose tests catch `TaskError`.

## Acceptance Criteria

- [ ] New parametrized test `tests/test_property_sections.py::test_plain_note_line_rejects_indented_fences`: the predicate returns false for `` ``` `` and `~~~` lines with zero to three leading spaces, and true for `"    ```"` (four spaces) and `"abc"`. Show it fails first with the predicate holding only the old check, then passes after the fix.
- [ ] Regression tests: `tests/test_property_sections.py::test_without_note` and `tests/test_property_sections.py::test_stamped_writes` pass under `make test`.

## History

- 2026-12-12T17:37:42Z plucky-white-heron → to-plan
- 2026-12-12T17:38:44Z plucky-white-heron: renumbered from TASK-DDKC5X
- 2026-12-12T20:00:11Z plan-loop: changed owner
- 2026-12-12T20:00:11Z plan-loop to-plan → planning
- 2026-12-12T20:01:04Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T20:01:10Z plan-loop planning → cold-read
- 2026-12-12T20:01:28Z plan-loop: cold read
- 2026-12-12T20:01:29Z plan-loop cold-read → planning
- 2026-12-12T20:01:38Z plan-loop: changed description, acceptance criteria
- 2026-12-12T20:01:39Z plan-loop planning → cold-read
- 2026-12-12T20:02:01Z plan-loop: cold read
- 2026-12-12T20:02:02Z plan-loop cold-read → planning
- 2026-12-12T20:02:10Z plan-loop planning → to-approve
- 2026-12-14T18:24:11Z zesty-ochre-toad: changed owner
