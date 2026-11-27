---
title: Say in every runner error note how to retry the ticket
status: cold-read
priority: high
created: 2026-11-27
provisional: true
---

## Description

### Why

On 2026-11-27 a planning session asked to investigate nine `error` tickets could not tell how to retry them. Each note ends with `Worktree: ...`, and landing failures add `Resolve the landing problem in <worktree> or the main checkout before retrying.`, which names no command. The route exists: `chitty run --errors` starts a repair agent (`src/chitty/roles/repair.md`), which fixes the cause and sets the ticket to `review`; `chitty run --ticket <ID>` on an `error` ticket refuses with `use chitty run --errors to repair it`. Only `src/chitty/roles/setup.md` mentions it.

### Change

In `src/chitty/run.py`, add a module-level constant `ERROR_RETRY` holding one line: ``Retry: fix the cause, then `chitty run --errors` repairs it and sets it to `review`.`` End every runner error note with it, after a blank line:

- `_runner_error_note(phase, error, worktree)`: after the `Worktree` line and any `Error output` block.
- The `Runner error (review): ... has no branch ...` note in the review branch of the run preparation (the `note = f"Runner error (review): ..."` line).

In `_land`, drop the `Resolve the landing problem in {worktree} or the main checkout before retrying.` sentence; re-raise the `ChittyError` unchanged (keep `from exc` or plain `raise`). The note already names the worktree.

Out of scope: changing the repair role, `--errors` selection, or notes written for other statuses (`Not started: ...`).

## Acceptance Criteria

- [ ] In `tests/test_property_runner_error_note.py`, the property `test_note` and the fixed case `test_extra_output_has_blank_line_before_fence` expect the note to end with a blank line and then `ERROR_RETRY` (imported from `chitty.run`), after the `Worktree` line or the `Error output` block. Fails without the change.
- [ ] In `tests/test_review_merge.py`, `test_missing_landing_command_records_error` also asserts that the branch copy of the ticket contains `ERROR_RETRY`. Fails without the change. Regression tests: the `assertNotIn("Resolve the landing problem", ...)` tests and the rest of `make check` pass.

## History

- 2026-11-27T08:52:14Z mellow-amber-wren → planning
- 2026-11-27T08:53:25Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T08:53:28Z mellow-amber-wren planning → cold-read
