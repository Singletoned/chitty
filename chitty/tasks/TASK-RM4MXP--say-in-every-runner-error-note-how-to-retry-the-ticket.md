---
title: Say in every runner error note how to retry the ticket
status: planning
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

## History

- 2026-11-27T08:52:14Z mellow-amber-wren → planning
