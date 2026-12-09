---
title: 'Dependencies: hold `doing` and `review` too'
status: done
labels:
  - needs-minor
created: 2026-12-07
moved_from: TASK-XRF3KS
---

## Description

Make `review` and `doing` tickets wait on unfinished or broken dependencies, as `todo` tickets do. Today the runner checks dependencies only for `todo`, so a dependency added after work starts, or a dependency reopened, lets it work or review a ticket whose dependency is unfinished. A held ticket keeps its status and branch, and the runner picks it up again once the dependency is done.

Widen every `todo`-only dependency gate to `review`, `doing` and `todo` (never `error`):

- `skip_reason` in `src/chitty/selection.py` (`if fact.status != "todo": return None`). `ranked`, `choose`, `eventual_queue` and `next_action` select through it.
- `empty_queue_summary` in `src/chitty/selection.py` (the `elif fact.status == "todo":` branch counting `waiting` and `broken dependency`).
- `_skip_reason` in `src/chitty/store.py` (`may_read_dependencies` needs `fm.status == "todo"`, so the `skipped` field of `chitty list --json` and the MCP list never sees other statuses' dependencies).
- `_ticket_action` in `src/chitty/store.py` (`cannot run <ID>: it has unfinished dependencies` only for `todo`).
- `docs/plan/next-action-and-runner.md`: replace "`doing` and `review` ignore dependencies" with the new rule; every ticket waiting on a dependency, not every `todo`, counts as idle.

Out of scope: `error` tickets and `chitty run --errors`; marker or message wording.

## Acceptance Criteria

- [x] Property oracles in `tests/test_property_next.py` (Hypothesis varies statuses, dependency states, modes, owner and order): `test_choice_obeys_filters_and_independent_order`, `test_empty_queue_summary_properties` and `test_untestable_owner_is_owned_skip_reason` expect a `review` or `doing` ticket with an unfinished or broken dependency to be skipped, counted and marked exactly as a `todo` one. They fail before the `selection.py` change.
- [x] `tests/test_next.py::test_numeric_id_ordering_and_unmet_doing_dependency`, renamed `test_numeric_id_ordering_and_unmet_active_dependency`: with a `doing` and a `review` ticket each depending on an unfinished ticket, `next_action` picks a ready `todo`, and `chitty list --json` gives both a `skipped` value starting `🔗`; after the dependency is `done` (committed on the test repository's `main` if it has one), `next_action` picks the `review` ticket. The `next_action` part fails before the `selection.py` change; the `skipped` part fails before the `store.py` `_skip_reason` change.
- [x] `tests/test_next.py::test_explicit_ticket_action_validates_status_and_dependencies`: `ticket_action` also refuses a `doing` and a `review` ticket with an unfinished dependency, matching `unfinished dependencies`. Fails before the `_ticket_action` change.

## Plan

Update independent property and integration tests first and verify they fail; extend active-status dependency checks in selection and store, update the runner design, then format and run checks and tests.

## Notes

### 2026-12-09T11:15:35Z daring-violet-wren

Before the fix, focused tests failed for active selection, list skipped markers, explicit ticket action, and the skip-reason property; the other two generated properties did not hit a failing example in this run.

### 2026-12-09T11:18:13Z daring-violet-wren

Added explicit property examples: choice fails against original selection; summary fails with the selection gate fixed but the original summary gate restored (otherwise the property returns early because the old chooser selects the ticket).

### 2026-12-09T11:32:19Z kind-jade-toad

Reviewed: Full diff inspected; make check and make test passed (1847 tests).
1: pass - All three property tests pass; restoring the old selection gate fails choice and skip-reason properties, and restoring the old summary gate fails the summary property (expected waiting, got None).
2: pass - Integration test passes; restoring old selection fails next_action (TASK-15 instead of TASK-9, with marker assertions temporarily omitted), and restoring old store fails the skipped marker assertion.
3: pass - Explicit action test passes; restoring old store fails with DID NOT RAISE ChittyError. All pre-fix checks used pytest in a temporary detached worktree.

## Summary

Active review and doing tickets now wait on unfinished or broken dependencies in selection, idle summaries, list markers and explicit runs. Updated property and integration coverage and runner design. Verified failing pre-fix cases, make check and make test (1847 passed).

## History

- 2026-12-07T23:22:09Z kind-ochre-toad → to-plan
- 2026-12-07T23:22:12Z kind-ochre-toad: renumbered from TASK-XRF3KS
- 2026-12-07T23:27:02Z kind-ochre-toad to-plan → planning
- 2026-12-07T23:27:06Z kind-ochre-toad planning → cold-read
- 2026-12-07T23:27:30Z kind-ochre-toad: cold read
- 2026-12-07T23:27:34Z kind-ochre-toad cold-read → planning
- 2026-12-07T23:27:45Z kind-ochre-toad: changed notes
- 2026-12-07T23:27:45Z kind-ochre-toad planning → to-plan
- 2026-12-08T00:20:04Z plan-loop: changed owner
- 2026-12-08T00:20:04Z plan-loop to-plan → planning
- 2026-12-08T00:21:26Z plan-loop: replaced notes; changed labels, description, acceptance criteria
- 2026-12-08T00:21:35Z plan-loop planning → cold-read
- 2026-12-08T00:22:09Z plan-loop: cold read
- 2026-12-08T00:22:16Z plan-loop cold-read → planning
- 2026-12-08T00:22:41Z plan-loop: changed description, acceptance criteria
- 2026-12-08T00:22:46Z plan-loop planning → cold-read
- 2026-12-08T00:23:12Z plan-loop: cold read
- 2026-12-08T00:23:14Z plan-loop cold-read → planning
- 2026-12-08T00:23:27Z plan-loop: changed acceptance criteria
- 2026-12-08T00:23:35Z plan-loop planning → to-approve
- 2026-12-09T10:03:58Z human: changed owner
- 2026-12-09T10:03:58Z human to-approve → todo
- 2026-12-09T11:11:49Z daring-violet-wren todo → doing
- 2026-12-09T11:14:15Z daring-violet-wren: ran work with agent_command
- 2026-12-09T11:14:30Z daring-violet-wren: wrote the plan
- 2026-12-09T11:15:35Z daring-violet-wren: changed notes
- 2026-12-09T11:18:13Z daring-violet-wren: changed notes
- 2026-12-09T11:22:49Z daring-violet-wren: changed summary
- 2026-12-09T11:25:02Z daring-violet-wren: changed owner
- 2026-12-09T11:25:02Z daring-violet-wren doing → review
- 2026-12-09T11:28:29Z kind-jade-toad: ran review with agent_command
- 2026-12-09T11:32:19Z kind-jade-toad: changed notes; ticked acceptance criteria
- 2026-12-09T11:32:19Z kind-jade-toad review → done
