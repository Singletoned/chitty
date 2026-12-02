---
title: "Landing: ticket edits in any `chitty/` directory"
status: done
labels:
  - epic:TASK-262
created: 2026-12-01
moved_from: TASK-B8E8GC
---

## Description

- Part of removing contexts (`TASK-262`). Landing decides whether a branch changes only tickets by checking paths against the configured contexts. Once `TASK-10185` leaves only `tasks` configured, edits to tickets in `chitty/human/` or `chitty/backlog/` would stop counting as ticket edits.
- Make both checks accept a path under any directory directly beneath `chitty/` whose name is a valid context name (`CONTEXT_NAME_RE` in `src/chitty/config.py`) and is not `archive`, configured or not. `archive` can never be a context name (`RESERVED_CONTEXT_NAMES`); archived tickets sit in `chitty/<context>/archive/` and still count. Split the path into parts rather than matching string prefixes:
  - `_only_ticket_paths` in `src/chitty/run.py` (called at the two quick-rebase sites in the landing loop): drop its `contexts` argument.
  - `_ticket_id` in `src/chitty/land.py`, used by `chitty land`.
- Out of scope: anything else that reads `config.contexts` (`TASK-10185`).

## Acceptance Criteria

- [ ] Property test `tests/test_property_landing_paths.py::TestOnlyTicketPaths::test_property`, rewritten for the one-argument `_only_ticket_paths(paths)` (Hypothesis): for any list of paths, in any order, the result is true exactly when every path splits into `chitty`, a valid context name other than `archive`, and at least one more part (so `chitty/human/x.md` and `chitty/human/archive/x.md` pass; `chitty/archive/x.md`, `chitty/tasks.d/x.md` and `chitty/human/` do not). To see it fail today, call the old `_only_ticket_paths([...], ["tasks"])` on a `chitty/human/` path: it is rejected.
- [ ] New test `tests/test_land.py::TestLandUnconfiguredDirectory`: on a `plan/` branch whose only change is an edit to `chitty/other/OTHER-1--x.md` (no `other` context configured), `chitty land` fast-forwards `main` instead of failing with `not a ticket file`. It fails today.

## Plan

Share path validation between landing checks using valid, non-reserved context names; update the property test and add an unconfigured-directory landing integration test, verify both fail before the fix, then format and run checks.

## Notes

### 2026-12-02T02:53:42Z able-fawn-adder

Before the fix, the unconfigured-directory integration test failed with not a ticket file; the property test failed on the old signature, and an explicit assertion for chitty/human/x.md with only tasks configured failed.

### 2026-12-02T03:04:21Z upbeat-pearl-heron

Reviewed: implementation and complete diff checked; `make check` passed (1559 tests).
1: pass - `make check` passes the property test; at the merge base, applying the test and adapting its call to the old signature with `["tasks"]` makes `pytest -q tests/test_property_landing_paths.py::TestOnlyTicketPaths::test_property` fail on `chitty/human/x.md` (False != True).
2: pass - `make check` passes the landing integration test; at the merge base, `pytest -q tests/test_land.py::TestLandUnconfiguredDirectory` fails with `not a ticket file: chitty/other/OTHER-1--x.md`.

## Summary

Landing and quick rebases now recognize valid unconfigured ticket directories; added property and landing integration coverage. Both bug cases were verified against the old behavior. make check passed.

## History

- 2026-12-01T22:09:05Z plan-loop → planning
- 2026-12-01T22:09:59Z plan-loop planning → cold-read
- 2026-12-01T22:10:43Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:11:57Z plan-loop: changed description
- 2026-12-01T22:13:24Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-B8E8GC
- 2026-12-01T22:23:25Z human: changed owner
- 2026-12-01T22:23:25Z human to-approve → todo
- 2026-12-02T02:50:51Z able-fawn-adder todo → doing
- 2026-12-02T02:53:07Z able-fawn-adder: wrote the plan
- 2026-12-02T02:53:42Z able-fawn-adder: changed notes
- 2026-12-02T02:56:35Z able-fawn-adder: changed summary
- 2026-12-02T02:58:42Z able-fawn-adder doing → review
- 2026-12-02T03:04:21Z upbeat-pearl-heron: changed notes
- 2026-12-02T03:04:21Z upbeat-pearl-heron review → done
