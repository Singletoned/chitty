---
title: Clear `human` owner when leaving `blocked` for planning or work
status: done
created: 2026-11-28
---

## Description

### Why

Escalation (`_escalate` in `src/chitty/store.py`) and dirty-worktree review blocks (`_block_dirty_review` in `src/chitty/run.py`) set `status: blocked` and `owner: human`. When a planner or person moves that ticket out of `blocked` (for example `blocked` → `cold-read` → `planning` → `todo`, as happened on `echonomicon TASK-217`), `owner: human` stays set unless cleared by hand. `chitty list` then shows the human icon and `chitty run` skips the ticket.

### Change

In `src/chitty/store.py`, add a module-level constant `UNBLOCK_CLEAR_OWNER_STATUSES = frozenset({"backlog", "to-plan", "planning", "cold-read", "todo", "doing"})`.

In `check_edit` (`src/chitty/store.py`), when `previous_status == "blocked"`, `task.frontmatter.owner == "human"`, `edit.owner is None`, and `edit.status in UNBLOCK_CLEAR_OWNER_STATUSES`, return `replace(edit, owner="")`. `Edit.apply` then clears `owner` and `_history_action` records `changed owner`.

Leave `edit.owner` unchanged in every other case:

- the caller sets `edit.owner` explicitly (including `"human"`, another name, or `""`);
- `previous_status` is not `"blocked"`;
- `task.frontmatter.owner` is not `"human"` (for example `None`, `"untestable"`, or an agent name);
- `edit.status` is `None` or outside `UNBLOCK_CLEAR_OWNER_STATUSES` (`"blocked"`, `"review"`, `"done"`, `"error"`, `"dropped"`).

All callers (`chitty edit`, `chitty edit --human`, planning-branch edits, and MCP `edit`) pass through `Repo._edit_stored` and `check_edit`, so they share this behaviour.

### Out of scope

Warnings in `chitty check` for `todo` tickets owned by `human`; distinguishing escalated `owner: human` from a manually set `owner: human` (human work belongs in the `human` context, or can pass `--owner human` when unblocking).

## Acceptance Criteria

- [x] In `tests/test_check_edit.py::TestCheckEdit::test_unblocking_clears_human_owner`, a Hypothesis property test of `check_edit` draws `previous_status` from `chitty.model.STATUSES` excluding `doing` and `review`, `new_status` from `None` and `chitty.model.STATUSES`, `current_owner` from `None`, `"human"`, `"untestable"`, and `"agent"`, and `edit_owner` from `None`, `""`, `"human"`, and `"agent"`, with `note` set so `blocked` transitions are valid. Assert independently of `UNBLOCK_CLEAR_OWNER_STATUSES` that `result.owner` is `""` when `previous_status == "blocked"`, `current_owner == "human"`, `edit_owner is None`, and `new_status` is one of `"backlog"`, `"to-plan"`, `"planning"`, `"cold-read"`, `"todo"`, or `"doing"`, and equals `edit_owner` otherwise; include an `@example` for `("blocked", "cold-read", "human", None)`. Fails without the change.
- [x] In `tests/test_cli.py::TestReviewStatus::test_unblocking_escalated_ticket_clears_human_owner`, escalating a ticket through three `self.fail_review` calls and moving it `blocked` → `cold-read` → `planning` → `todo` with `chitty edit` leaves `owner` as `None` in `chitty show --json`, while moving a `blocked` ticket with `owner: human` using `-s todo --owner human` keeps `owner` as `"human"`. Fails without the change. Regression tests: `tests/test_cli.py::TestReviewStatus::test_third_failed_review_escalates_to_a_human` and `tests/test_cli.py::TestReviewStatus::test_third_planning_return_reports_escalation` pass unchanged. `make check` passes.

## Plan

Add property and CLI regression tests, verify they fail before the fix, then clear implicit human ownership on qualifying blocked transitions in check_edit. Format, run checks, and hand off for review.

## Notes

Before the fix, both new tests failed: check_edit retained None instead of clearing the owner, and the CLI retained human after the planning transitions.

Reviewed: implementation and complete diff meet the criteria.
1: pass - property test passes in make check; on merge-base with branch tests applied, pytest test_unblocking_clears_human_owner fails with None != '' for the explicit blocked-to-cold-read example.
2: pass - make check passes (1404 tests), including both unchanged escalation regression tests and the CLI test; on merge-base with branch tests applied, pytest test_unblocking_escalated_ticket_clears_human_owner fails with 'human' is not None.

## Summary

Clear implicit human ownership when moving blocked tickets back to planning or work, while preserving explicit owner edits. Property and CLI tests failed before the fix and pass afterward; make check passes.

## History

- 2026-11-28T13:02:05Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:05Z mellow-pearl-adder: changed notes
- 2026-11-28T18:26:57Z witty-white-ibis backlog → planning
- 2026-11-28T18:28:20Z witty-white-ibis: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T18:28:20Z witty-white-ibis planning → cold-read
- 2026-11-28T18:30:28Z witty-white-ibis: changed acceptance criteria
- 2026-11-28T18:30:28Z witty-white-ibis cold-read → planning
- 2026-11-28T18:30:29Z witty-white-ibis planning → todo
- 2026-11-28T18:35:51Z jolly-russet-toad todo → doing
- 2026-11-28T19:33:48Z jolly-russet-toad: wrote the plan
- 2026-11-28T19:34:10Z jolly-russet-toad: changed notes
- 2026-11-28T19:36:23Z jolly-russet-toad: changed summary
- 2026-11-28T19:38:15Z jolly-russet-toad doing → review
- 2026-11-28T19:43:22Z brisk-hazel-gannet: changed notes; ticked acceptance criteria
- 2026-11-28T19:43:22Z brisk-hazel-gannet review → done
