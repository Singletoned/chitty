---
title: Say in every runner error note how to retry the ticket
status: done
priority: high
created: 2026-11-27
moved_from: TASK-RM4MXP
---

## Description

### Why

On 2026-11-27 a planning session asked to investigate nine `error` tickets could not tell how to retry them. Each note ends with `Worktree: ...`, and landing failures add `Resolve the landing problem in <worktree> or the main checkout before retrying.`, which names no command. The route exists: `chitty run --errors` starts a repair agent (`src/chitty/roles/repair.md`), which fixes the cause and sets the ticket to `review`; `chitty run --ticket <ID>` on an `error` ticket refuses with `` use `chitty run --errors` to repair it ``. The ticket note, which is what a session reads, never says so.

### Change

In `src/chitty/run.py`, add a module-level constant `ERROR_RETRY` holding one line: `` Retry: fix the cause, then `chitty run --errors` repairs it and sets it to `review`. `` End every runner error note with it, after a blank line:

- `_runner_error_note(phase, error, worktree)`: after the `Worktree` line and any `Error output` block.
- The `Runner error (review): ... has no branch ...` note written in the run preparation (`note = f"Runner error (review): ..."`).

In `_land`, delete the `try`/`except` wrapper: inside the landing lock, return `_land_locked(...)` directly. The wrapper only added the `Resolve the landing problem ...` sentence; its `except LandingCheckFailed: raise` branch is already a no-op.

Out of scope: the repair role, `--errors` selection, and notes for other statuses (`Not started: ...`, `Review failed (integration): ...`).

## Acceptance Criteria

- [x] In `tests/test_property_runner_error_note.py`, the fixed case `test_extra_output_has_blank_line_before_fence` expects the literal string ending ```` "```\n\nRetry: fix the cause, then `chitty run --errors` repairs it and sets it to `review`." ````, and the property `test_note` expects `expected + "\n\n" + ERROR_RETRY` (imported from `chitty.run`). Run the fixed case before the change with the import left out: it fails on the missing line.
- [x] In `tests/test_review_merge.py`, `test_missing_landing_command_records_error` asserts the branch copy of the ticket contains `ERROR_RETRY`, and `test_missing_review_branch_errors_and_is_selected_for_repair` asserts its `notes` contain it. Both fail without the change. Regression tests: the `assertNotIn("Resolve the landing problem", ...)` tests and the rest of `make check` pass.

## Plan

Add failing coverage for retry guidance in formatted and persisted runner errors, then append a shared retry line and simplify landing error handling. Run formatting and checks before handoff.

## Notes

Before the fix, the fixed formatter test and both targeted review merge tests failed because the retry line was missing.

Reviewed: runner errors include the shared retry guidance and landing no longer adds the obsolete sentence.
1: pass - fixed case and property pass in `make check`; the fixed case fails against the merge base with the retry line missing (temporary worktree, patched tests with the constant local).
2: pass - both targeted `TestReviewMerge` tests fail against the merge base with `ERROR_RETRY` absent; `make check` passes all 1,326 tests, including the regression assertions.

## Summary

Runner error notes now end with shared repair guidance; landing errors no longer add the obsolete resolution sentence. The three targeted tests failed before the fix, and make check passes.

## History

- 2026-11-27T08:52:14Z mellow-amber-wren → planning
- 2026-11-27T08:53:25Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T08:53:28Z mellow-amber-wren planning → cold-read
- 2026-11-27T08:54:31Z mellow-amber-wren: changed description
- 2026-11-27T08:54:31Z mellow-amber-wren cold-read → planning
- 2026-11-27T08:54:33Z mellow-amber-wren: replaced notes; changed acceptance criteria
- 2026-11-27T08:54:35Z mellow-amber-wren planning → todo
- 2026-11-27T08:54:46Z mellow-amber-wren: renumbered from TASK-RM4MXP
- 2026-11-27T09:13:48Z vivid-yellow-newt todo → doing
- 2026-11-27T09:17:14Z vivid-yellow-newt: wrote the plan
- 2026-11-27T09:18:02Z vivid-yellow-newt: changed notes
- 2026-11-27T09:22:16Z vivid-yellow-newt: changed summary
- 2026-11-27T09:24:22Z vivid-yellow-newt doing → review
- 2026-11-27T09:30:53Z brisk-dusky-urchin: changed notes; ticked acceptance criteria
- 2026-11-27T09:30:53Z brisk-dusky-urchin review → done
