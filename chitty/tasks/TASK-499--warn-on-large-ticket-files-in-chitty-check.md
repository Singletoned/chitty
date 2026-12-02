---
title: Warn on large ticket files in `chitty check`
status: done
labels:
  - epic:TASK-10150
created: 2026-11-21
---

## Description

A ticket file can grow too large for agents to read cheaply. TASK-378 reached 112 KB, mostly runner check output pasted into Notes; TASK-353 moved that output to `.chitty/check.log`, but nothing flags a large ticket whatever the cause. Several done tickets on `main` are still 30–47 KB, almost all Notes.

Add a `chitty check` warning when a ticket file is larger than `MAX_TICKET_BYTES = 20_000` (a module constant in `src/chitty/check.py`, beside `MAX_SPEC_WORDS`). The warning names the size, the limit, and the section with the most bytes, so the planner knows what to trim, for example:

`ticket file is 24510 bytes; trim it below 20000 (largest section: Notes, 21003 bytes)`

Apply it to the same statuses as the existing specification-size warning (`to-plan`, `planning`, `cold-read`, `to-approve`, `todo`), in the per-ticket block of `check()`. Measure the file as `path.stat().st_size`, and each section as the UTF-8 bytes of `task.section(name)` for the names in `SECTION_ORDER` (`src/chitty/model.py`), counting an absent section as 0; on a tie, name the first in `SECTION_ORDER`. `chitty edit` already shows check warnings on moves to `cold-read`, `to-approve` and `todo` (`checked_move` in `src/chitty/store.py`), so planners see it then, or from `chitty check`.

Out of scope: warnings for `doing`, `review` or done tickets; trimming or rewriting tickets automatically; changing the other limits.

## Acceptance Criteria

- [x] New property test method `test_file_size_warning` in the existing `tests/test_check_ticket_size.py::TestTicketSizeWarnings`, using Hypothesis like `test_limits` beside it: varying the status over `STATUSES` and the sizes of Description and Notes so the file falls either side of `MAX_TICKET_BYTES`, `check()` returns exactly one `warning`-severity problem for the ticket containing `ticket file is` when the status is one of `to-plan`, `planning`, `cold-read`, `to-approve`, `todo` and the file's `st_size` is larger than `MAX_TICKET_BYTES`, and none otherwise; the warning names the largest section by the tie rule above.
- [x] Regression tests: `tests/test_check_ticket_size.py::TestTicketSizeWarnings::test_limits` and `tests/test_check.py` pass.

## Plan

Add a property test covering file size, status, UTF-8 section sizes and ties; verify it fails first. Add the warning alongside existing size checks, then format, run checks and hand off.

## Notes

### 2026-12-02T16:41:20Z zesty-yellow-vole

The new property test failed before the implementation: a 20000-byte UTF-8 Notes section in a to-plan ticket produced no file-size warning. It passes with the change; make check passed.

### 2026-12-02T16:47:26Z youthful-lilac-crane

Reviewed: Implementation matches the specified size, status and section rules.
1: pass - With PYTHONPATH=src, pytest test_file_size_warning passed; applying the test alone to the merge base failed with 0 warnings instead of 1 for the explicit todo example.
2: pass - With PYTHONPATH=src, pytest test_limits and tests/test_check.py passed (18 tests including criterion 1, 8 subtests).

## Summary

Added the 20000-byte planning-ticket warning, reporting the largest UTF-8 section with stable tie ordering. Property tests cover statuses, section sizes, Unicode and ties; make check passed.

## History

- 2026-11-21T07:58:03Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:04Z nimble-umber-gannet: changed notes
- 2026-11-30T20:30:22Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:29Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:22Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T00:13:18Z plan-loop: changed owner
- 2026-12-02T00:13:18Z plan-loop to-plan → planning
- 2026-12-02T00:14:24Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T00:14:24Z plan-loop planning → cold-read
- 2026-12-02T00:15:17Z plan-loop: changed description, acceptance criteria
- 2026-12-02T00:15:17Z plan-loop cold-read → planning
- 2026-12-02T00:15:19Z plan-loop planning → to-approve
- 2026-12-02T11:40:14Z human: changed owner
- 2026-12-02T11:40:14Z human to-approve → todo
- 2026-12-02T16:35:38Z zesty-yellow-vole todo → doing
- 2026-12-02T16:38:14Z zesty-yellow-vole: wrote the plan
- 2026-12-02T16:41:20Z zesty-yellow-vole: changed notes, summary
- 2026-12-02T16:43:34Z zesty-yellow-vole doing → review
- 2026-12-02T16:47:26Z youthful-lilac-crane: changed notes; ticked acceptance criteria
- 2026-12-02T16:47:26Z youthful-lilac-crane review → done
