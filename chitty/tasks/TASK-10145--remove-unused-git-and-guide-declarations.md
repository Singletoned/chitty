---
title: Remove unused Git and guide declarations
status: done
priority: low
difficulty: low
created: 2026-11-29
moved_from: TASK-FSFQED
---

## Description

`vulture` flagged `short_sha` in `src/chitty/git.py` and `GUIDE_HEADING` in `src/chitty/store.py`. A tracked search across `src`, `tests` and `scripts` found only their definitions. Neither is registered with Click or MCP, and neither is exported as a documented API.

Delete just those two declarations. Keep the Git and guide behavior unchanged; do not suppress Vulture findings or clean up its other warnings in this ticket. No property test: this removes code without callers, and the existing suite checks the kept behavior.

## Acceptance Criteria

- [x] `git grep -nE "short_sha|GUIDE_HEADING" -- src tests scripts` finds no matches.
- [x] Regression tests: `make check` passes with existing Git and guide tests unchanged.

## Plan

Remove the two unreferenced declarations, verify the tracked search is empty, and run the existing checks without changing tests.

## Notes

Reviewed: The diff removes only the two unused declarations; existing tests are unchanged.
1: pass - git grep -nE 'short_sha|GUIDE_HEADING' -- src tests scripts returned no matches (exit 1).
2: pass - make check passed: 1468 tests and 814 subtests; git diff --name-only main...HEAD -- tests was empty.

## Summary

Removed the two unused declarations. The tracked search is empty and make check passes with existing tests unchanged.

## History

- 2026-11-29T09:31:28Z honest-bronze-crane → planning
- 2026-11-29T09:32:07Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:34:14Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:38:37Z honest-bronze-crane: renumbered from TASK-FSFQED
- 2026-11-29T14:38:53Z upbeat-jade-quail todo → doing
- 2026-11-29T14:41:01Z upbeat-jade-quail: wrote the plan
- 2026-11-29T14:43:11Z upbeat-jade-quail: changed summary
- 2026-11-29T14:45:05Z upbeat-jade-quail doing → review
- 2026-11-29T14:50:15Z eager-amber-marten: changed notes; ticked acceptance criteria
- 2026-11-29T14:50:15Z eager-amber-marten review → done
