---
title: 'Provisional IDs: no vowels, so no words'
status: todo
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

- [ ] Property test `tests/test_property_provisional.py::test_suffix_round_trips` also asserts that no drawn suffix contains any of `A`, `E`, `I`, `O`, `U` or `Y`, and that `PROVISIONAL_LETTERS` contains none of them.
- [ ] `tests/test_property_provisional.py::test_suffix_uses_boundary_draws` expects `BBBBBB` for draw 0 (highest stays `Z99999`); it fails before the change, which gives `AAAAAA`.
- [ ] Regression tests: `make test` passes, including `tests/test_property_renumbering.py`, `tests/test_provisional_link_guard.py` and `tests/test_renumber_provisional.py` unchanged, so existing IDs with vowels still parse and renumber.

## Notes

### 2026-12-12T21:48:25Z golden-jade-jay

Suggestion origin: circuitry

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
