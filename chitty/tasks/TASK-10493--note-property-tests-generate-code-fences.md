---
title: 'Note property tests: generate code fences'
status: todo
labels:
  - bug
created: 2026-12-12
moved_from: TASK-DDKC5X
---

## Description

`make thorough` failed in `tests/test_property_sections.py::test_without_note` with `writes=[('0', ' ```')]`: `with_stamped_note` refused the note with `Notes text changed section boundaries; use ### for headings and close code fences`. Chitty is right to refuse an unclosed fence. The test is wrong.

`NOTE_LINE` creates random characters and filters out lines starting with `` ``` `` or `~~~`. The filter misses fences indented by one to three spaces. Hypothesis draws those so rarely that only a lucky `thorough` run hit one. The note tests also never see a closed code block, so they never check that adding or removing a note copes with fenced text.

Change, all in `tests/test_property_sections.py`:

- Build note lines from pieces, as `LINE` does: plain text plus fence lines (`` ``` ``, `~~~`, `"  ```"`, `"   ~~~"`, `"```python"`, and `"    ```"`, which is not a fence). Drop the fence part of the `NOTE_LINE` filter.
- In `test_without_note` and `test_stamped_writes`, a generated write may be refused with `TaskError` only when its text contains `` ``` `` or `~~~`. This is a broad allowance so the property need not copy Chitty's fence rules; the fixed tests below pin which fenced notes must be accepted. A refused write must leave `task.render()` unchanged and is left out of the expected notes. Keep the existing rules for embedded reference headings and repeated references in `test_stamped_writes`.
- `test_without_note` draws removals with `st.data()`, which `@example` cannot supply. Replace it with a `@given` argument that chooses the removals, so explicit examples work.

Out of scope: changing how `src/chitty/model.py` treats fences.

## Acceptance Criteria

- [ ] `test_without_note` and `test_stamped_writes` each get an `@example` whose only write is `" ```"`. Both fail before the change (unhandled `TaskError`) and pass after.
- [ ] New test `tests/test_property_sections.py::test_without_note_keeps_fenced_neighbour` (regression test): a note `"```\nabc\n```"` is accepted next to another note, and removing the other note leaves the fenced note's text unchanged.
- [ ] Regression tests: `tests/test_property_sections.py` passes under `make test` and `make thorough`.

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
- 2026-12-14T21:08:53Z plan-loop: changed title, description, acceptance criteria
- 2026-12-14T21:08:53Z plan-loop to-approve → planning
- 2026-12-14T21:08:54Z plan-loop planning → cold-read
- 2026-12-14T21:09:29Z plan-loop: cold read
- 2026-12-14T21:09:30Z plan-loop cold-read → planning
- 2026-12-14T21:09:46Z plan-loop: changed description, acceptance criteria
- 2026-12-14T21:09:47Z plan-loop planning → cold-read
- 2026-12-14T21:10:09Z plan-loop: cold read
- 2026-12-14T21:10:10Z plan-loop cold-read → planning
- 2026-12-14T21:10:19Z plan-loop planning → to-approve
- 2026-12-14T21:25:35Z human to-approve → todo
