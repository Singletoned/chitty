---
title: 'Note property tests: generate code fences'
status: done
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

- [x] `test_without_note` and `test_stamped_writes` each get an `@example` whose only write is `" ```"`. Both fail before the change (unhandled `TaskError`) and pass after.
- [x] New test `tests/test_property_sections.py::test_without_note_keeps_fenced_neighbour` (regression test): a note `"```\nabc\n```"` is accepted next to another note, and removing the other note leaves the fenced note's text unchanged.
- [x] Regression tests: `tests/test_property_sections.py` passes under `make test` and `make thorough`.

## Plan

Add explicit failing fence examples, then generate fence lines and handle only fence-related refusals while preserving existing invariants. Replace dynamic removal draws with generated selectors, add a fenced-neighbour regression, and run formatting and checks plus both test profiles.

## Notes

### 2026-12-14T21:42:34Z nimble-khaki-kestrel

Both explicit indented-fence examples failed before the refusal handling with the expected unhandled TaskError; targeted pytest reported 2 failures.

### 2026-12-14T21:53:05Z nimble-khaki-kestrel

make thorough passed tests/test_property_sections.py but failed unrelated tests/test_recall.py::test_recall_unheld_ticket for status backlog and reason 0\*: expected 0\* but CLI returned 0\*. Reported separately; did not rerun the failing property.

### 2026-12-14T21:59:45Z quick-bronze-adder

Reviewed: Property tests exercise fenced notes and preserve the existing invariants.
1: pass - Both explicit examples pass in `TEST_TIER=check .venv/bin/pytest -q tests/test_property_sections.py`; removing the two refusal handlers in a detached HEAD worktree made both targeted tests fail with `TaskError: Notes text changed section boundaries` on the explicit indented fence.
2: pass - `test_without_note_keeps_fenced_neighbour` passes in the targeted run and checks the preserved fenced text.
3: pass - The section tests passed under both `TEST_TIER=check` and `TEST_TIER=thorough` targeted pytest runs (6 passed each); worker reports `make test` passed and section tests passed in `make thorough`, whose unrelated recall failure was reported separately. `make check` passes.

## Summary

Expanded note property generators with fence lines, verified indented unclosed fence examples fail before the change, and added a closed-fence neighbour regression. make check and make test pass; the relevant tests passed in make thorough, but that full run failed an unrelated recall property (reported separately).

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
- 2026-12-14T21:39:34Z nimble-khaki-kestrel todo → doing
- 2026-12-14T21:41:54Z nimble-khaki-kestrel: ran work with agent_command
- 2026-12-14T21:42:08Z nimble-khaki-kestrel: wrote the plan
- 2026-12-14T21:42:34Z nimble-khaki-kestrel: changed notes
- 2026-12-14T21:53:05Z nimble-khaki-kestrel: changed notes
- 2026-12-14T21:53:10Z nimble-khaki-kestrel: changed summary
- 2026-12-14T21:55:11Z nimble-khaki-kestrel: changed owner
- 2026-12-14T21:55:11Z nimble-khaki-kestrel doing → review
- 2026-12-14T21:58:26Z quick-bronze-adder: ran review with agent_command
- 2026-12-14T21:59:45Z quick-bronze-adder: changed notes; ticked acceptance criteria
- 2026-12-14T21:59:45Z quick-bronze-adder review → done
