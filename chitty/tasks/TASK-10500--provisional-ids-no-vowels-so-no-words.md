---
title: 'Provisional IDs: no vowels, so no words'
status: done
priority: medium
created: 2026-12-12
moved_from: TASK-N9W9W5
---

## Description

Provisional ticket IDs can spell words. circuitry got `CIRCUIT-GAYSEX` on 2026-12-12. `provisional_suffix` in `src/chitty/ids.py` draws the suffix from `PROVISIONAL_LETTERS` (`ABCDEFGHJKMNPQRSTVWXYZ`, which already leaves out `I`, `L`, `O` and `U`) and `PROVISIONAL_DIGITS` (`23456789`).

Change: remove `A`, `E` and `Y` from `PROVISIONAL_LETTERS`, so drawn suffixes hold no vowels and almost never spell a word. `TaskId.parse` (`ID_RE`) still accepts any letters, so IDs already given out keep working.

Draw 0 now gives `B` and draw 1 gives `C`. Tests that mock `_provisional_draw` or fix the draw must expect the new letters while still checking collision redraw and exhaustion: `tests/test_property_provisional.py`, `tests/test_provisional_ids.py`, `tests/test_mcp.py` and `tests/test_authoritative_listing.py`. In the last, the pre-existing file must become `BBBBBB` so draw 0 still collides, and the redraw then gives `TASK-CBBBBB`. Fixtures that only write files named like `TASK-AAAAAA`, with no mocked draw, stay as they are.

Out of scope: lists of banned words, digits that look like letters, and changing IDs already given out.

## Acceptance Criteria

- [x] Property test `tests/test_property_provisional.py::test_suffix_round_trips` also asserts that no drawn suffix contains any of `A`, `E`, `I`, `O`, `U` or `Y`, and that `PROVISIONAL_LETTERS` contains none of them.
- [x] `tests/test_property_provisional.py::test_suffix_uses_boundary_draws` expects `BBBBBB` for draw 0 (highest stays `Z99999`); it fails before the change, which gives `AAAAAA`.
- [x] Regression tests: `make test` passes, including `tests/test_property_renumbering.py`, `tests/test_provisional_link_guard.py` and `tests/test_renumber_provisional.py` unchanged, so existing IDs with vowels still parse and renumber.

## Plan

Add vowel-exclusion and boundary regression assertions, verify they fail against the current generator, then remove vowels from the draw alphabet and update deterministic collision expectations. Run formatting, checks and the full test suite; retain parsing compatibility.

## Notes

### 2026-12-12T21:48:25Z golden-jade-jay

Suggestion origin: circuitry

### 2026-12-14T20:08:52Z able-white-puffin

Before the fix, both new property assertions failed: generated AAAAAA and alphabet contained vowels; the boundary test expected BBBBBB but got AAAAAA.

### 2026-12-14T20:19:30Z golden-indigo-newt

Reviewed: implementation and complete diff checked; make check passes.
1: pass - make test passes; applying the changed property test to the merge base and running pytest on test_suffix_round_trips fails on both AAAAAA and the vowel-containing alphabet.
2: pass - make test passes; the same base pytest run fails test_suffix_uses_boundary_draws with AAAAAA != BBBBBB.
3: pass - make test: 2018 passed, 767 subtests passed; the three named regression files are unchanged in the diff.

## Summary

Excluded vowels and Y from newly drawn provisional IDs while preserving parsing of existing IDs. Updated deterministic collision and boundary tests. Before the fix both new property tests failed; make check and make test pass (2018 tests).

## History

- 2026-12-12T21:48:24Z golden-jade-jay → backlog
- 2026-12-12T21:48:25Z golden-jade-jay: changed notes
- 2026-12-12T21:50:20Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:20Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-N9W9W5
- 2026-12-12T23:09:36Z plan-loop: changed owner
- 2026-12-12T23:09:36Z plan-loop to-plan → planning
- 2026-12-12T23:09:59Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:10:03Z plan-loop planning → cold-read
- 2026-12-12T23:10:20Z plan-loop: cold read
- 2026-12-12T23:10:21Z plan-loop cold-read → planning
- 2026-12-12T23:10:36Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:10:38Z plan-loop planning → cold-read
- 2026-12-12T23:10:58Z plan-loop: cold read
- 2026-12-12T23:10:59Z plan-loop cold-read → planning
- 2026-12-12T23:11:05Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:11:06Z plan-loop planning → cold-read
- 2026-12-12T23:11:23Z plan-loop: cold read
- 2026-12-12T23:11:24Z plan-loop cold-read → planning
- 2026-12-12T23:11:28Z plan-loop planning → to-approve
- 2026-12-14T12:01:28Z human to-approve → todo
- 2026-12-14T18:24:10Z zesty-ochre-toad: changed owner
- 2026-12-14T20:06:14Z able-white-puffin todo → doing
- 2026-12-14T20:08:21Z able-white-puffin: ran work with agent_command
- 2026-12-14T20:08:35Z able-white-puffin: wrote the plan
- 2026-12-14T20:08:52Z able-white-puffin: changed notes
- 2026-12-14T20:11:24Z able-white-puffin: changed summary
- 2026-12-14T20:13:36Z able-white-puffin: changed owner
- 2026-12-14T20:13:36Z able-white-puffin doing → review
- 2026-12-14T20:16:45Z golden-indigo-newt: ran review with agent_command
- 2026-12-14T20:19:30Z golden-indigo-newt: changed notes; ticked acceptance criteria
- 2026-12-14T20:19:30Z golden-indigo-newt review → done
