---
title: Add a `to-approve` status for planned tickets waiting for a person
status: done
labels:
  - needs-minor
  - epic:plan-loop
created: 2026-11-30
moved_from: TASK-GNN9ZQ
---

## Description

A planning loop (epic `epic:plan-loop`) will plan backlog tickets unattended and hand each finished ticket to a person, who approves it into `todo` from a review page. Today a finished plan can only sit in `planning`, which also means "a planner is working on it", so nothing can tell a ticket waiting for approval from one being planned.

Add status `to-approve`, between `cold-read` and `todo` in `STATUSES` (`src/chitty/model.py`). It means: planned and cold-read, waiting for a person to approve it into `todo`.

Change every place that lists statuses, following how `to-plan` was added (commit `5ac1bbd9d`):

- `src/chitty/model.py`: `STATUSES`, `Frontmatter.status`, `DEFAULT_LIST_STATUSES`, `STATUS_GLYPHS` (`🛂`), `STATUS_LABELS` (`apprv`).
- `src/chitty/mcp.py`: the `Status` literal and the list tool's description of default statuses.
- `src/chitty/cli.py`: the `list --status` help text.
- `src/chitty/check.py`: wherever a rule applies to `todo` (size, cold-read count, and the `todo`-only notes-word limit), apply it to `to-approve` too.
- `src/chitty/store.py`: the checked move in `_commit` and `UNBLOCK_CLEAR_OWNER_STATUSES`. Leave `HUMAN_DONE_SUMMARY_STATUSES` alone: like `todo`, a `to-approve` ticket cannot go straight to `done`.
- `README.md` and `docs/plan/cli.md` (default list statuses), the flow line in `docs/plan/pipeline-and-feedback.md`, and the status list in `docs/plan/task-file.md`.

`chitty next` and `chitty run` already skip any status not in `job_order`, so they need no change; the test pins that.

Out of scope: who moves tickets into or out of `to-approve` (the planning loop tickets do that), guide wording (ordinary planners still go straight to `todo`), and a migration (no ticket has this status yet).

No new property test: this adds one value to a small fixed set. The existing property tests draw statuses from `STATUSES` (`tests/ticket_strategies.py`), so they cover the new value.

## Acceptance Criteria

- [x] `tests/test_status_to_approve.py::TestToApprove::test_planned_ticket_waits_for_approval`: through the CLI and through MCP `edit`, a ticket moves `planning` → `to-approve` → `todo`; plain `chitty list` and MCP `list` with no status include it, and `chitty list` shows it with glyph `🛂` and label `apprv`; `chitty next` never selects a `to-approve` ticket.
- [x] `tests/test_status_to_approve.py::TestToApprove::test_move_to_approve_is_checked_like_todo`: moving a ticket to `to-approve` prints the same `chitty check` warnings as moving it to `todo`, including the notes-word warning.

## Plan

Add the status across model, front ends, checking, and documentation; exercise CLI and MCP transitions, default listing, selection, and equivalent warnings with focused tests, then run the project checks.

## Notes

Both focused acceptance tests fail against the original implementation because it rejects to-approve; both pass with the change.

Decided: provisional to-approve tickets remain renumberable -> include them, because they are unstarted and the existing rule includes every status before doing.

Reviewed: complete diff inspected; make check passed (1471 tests).
1: pass - test_planned_ticket_waits_for_approval passes in make check; on merge base with branch test and PYTHONPATH pointing to its src, pytest failed because CLI rejects to-approve.
2: pass - test_move_to_approve_is_checked_like_todo passes in make check; same merge-base pytest failed because CLI rejects to-approve.

## Summary

Added to-approve across status handling, default lists, checks, and documentation. CLI and MCP acceptance tests pass; both failed on the original implementation. make check passes.

## History

- 2026-11-30T21:37:29Z vivid-khaki-otter → planning
- 2026-11-30T21:38:53Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:40:27Z vivid-khaki-otter: changed description, acceptance criteria
- 2026-11-30T21:42:31Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:33Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-GNN9ZQ
- 2026-11-30T21:43:52Z jolly-zinc-quail todo → doing
- 2026-11-30T21:46:23Z jolly-zinc-quail: wrote the plan
- 2026-11-30T21:47:25Z jolly-zinc-quail: changed notes
- 2026-11-30T21:49:51Z jolly-zinc-quail: changed notes
- 2026-11-30T21:52:07Z jolly-zinc-quail: changed summary
- 2026-11-30T21:54:20Z jolly-zinc-quail doing → review
- 2026-11-30T22:00:31Z jolly-bronze-eel: changed notes; ticked acceptance criteria
- 2026-11-30T22:00:31Z jolly-bronze-eel review → done
