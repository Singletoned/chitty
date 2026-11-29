---
title: Remove the unused ticket-write refusal formatter
status: done
difficulty: low
created: 2026-11-29
moved_from: TASK-AAQGZE
---

## Description

Mutmut found three survivors in the remote-branch advice in `chitty.write_guard.write_refusal`. They are not a user-facing test gap: only `tests/test_property_write_guard.py` calls the formatter. The original wiring plan (`TASK-385`) was superseded; the live checks and warnings are in `src/chitty/store.py`.

Delete the unused module and its isolated tests rather than extending coverage for abandoned behavior. Leave the live write checks and warnings alone. No new property test: existing CLI and MCP tests cover the live behavior and the new check verifies removal.

## Acceptance Criteria

- [x] Remove `src/chitty/write_guard.py` and `tests/test_property_write_guard.py`. `git grep -nE "write_guard|write_refusal" -- src tests` finds no matches.
- [x] Regression tests: `make check` passes with the existing cross-branch write and warning tests unchanged.

## Plan

Remove the unused formatter and its isolated property tests; verify no references remain and run the existing check suite without changing live write behavior.

## Notes

Reviewed: The removal is isolated and the existing checks pass.
1: pass - Both files are deleted; `git grep -nE 'write_guard|write_refusal' -- src tests` finds no matches.
2: pass - `make check` passed (1465 tests, 814 subtests); the diff leaves live code and existing cross-branch tests unchanged.

## Summary

Removed the unused write refusal formatter and its isolated tests. No references remain under src or tests; make check passed (1465 tests and 814 subtests). Live write checks and warnings are unchanged.

## History

- 2026-11-29T09:10:12Z honest-bronze-crane → planning
- 2026-11-29T09:10:19Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:10:44Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:10:48Z honest-bronze-crane: renumbered from TASK-AAQGZE
- 2026-11-29T13:36:40Z able-violet-otter todo → doing
- 2026-11-29T13:42:44Z able-violet-otter: wrote the plan
- 2026-11-29T13:49:47Z able-violet-otter: changed summary
- 2026-11-29T13:57:06Z able-violet-otter doing → review
- 2026-11-29T14:05:50Z vivid-umber-newt: changed notes; ticked acceptance criteria
- 2026-11-29T14:05:50Z vivid-umber-newt review → done
