---
title: Name owned tickets when `chitty run` finds no ticket
status: done
labels:
  - epic:TASK-10153
created: 2026-11-22
---

## Description

`chitty run --loop` waits without saying which tickets it skips. In taidy, a `review` ticket owned by `claude` and a `doing` ticket owned by `human` sat for over 30 minutes until the person found the owners by hand. The empty-queue message gives only counts, such as `1 human, 1 owned`.

Change `empty_queue_summary` in `src/chitty/selection.py` so its `human` and `owned` reasons name their tickets. `chitty next` and `chitty run` both print this summary (`next_queue` in `src/chitty/store.py`), so both change. The lines, each only when its count is non-zero, are in this order:

1. `N waiting: ...` (unchanged)
2. `N human: TASK-4, TASK-7`
3. `N owned: TASK-21 (claude), TASK-30 (opus)`
4. the remaining counts on one line, comma-separated in the current order: `to approve`, `running`, `not owned by X`, `broken dependency`, `conflict`

Lines 2 and 3 each list their tickets in `TaskId` order, at most `MAX_EMPTY_QUEUE_BLOCKERS`, then `, and N more` for the rest of that line. With `--owner X` there is no `owned` reason (other owners' tickets count as `not owned by X`), so no `owned` line.

Also remove the dead `untestable` reason. Since TASK-10390, `empty_queue_summary` never counts `untestable`, but its label list still names it, and the property test still expects an `untestable` count for tickets owned by `untestable`. The code counts these as `owned`. The fixed `check` profile misses this; `make thorough` fails with `'1 owned' == '1 untestable'`.

Update the empty-queue bullet in `docs/plan/next-action-and-runner.md` ("Nothing to pick") to describe these lines. Also correct its selection bullet: plain runs skip owned tickets, except `todo` and `doing` tickets owned by an agent in `[agent_commands]` (`agent_owners` in `empty_queue_summary` and `skip_reason`). No criterion checks the doc.

Out of scope: clearing an owner automatically when an agent returns a ticket to `review`. Owners are set on purpose (TASK-197), so the fix is to show them, not remove them.

## Acceptance Criteria

- [x] `tests/test_property_next.py::test_empty_queue_summary_properties` builds its expected text in the line order above, naming `human` and `owned` tickets in `TaskId` order with the per-line cap and the owner in parentheses for `owned`, and with no `untestable` reason. Hypothesis varies ticket facts, modes and `--owner`, and an `@example` has both the `human` and `owned` lines over the cap; the test fails on the current code.
- [x] `tests/test_next.py::test_next_explains_empty_queue_on_stderr` adds a `todo` ticket owned by `claude` (not in the fixture's `[agent_commands]`) in place of the one owned by `untestable`, and expects `1 human: <ID>` and then `1 owned: <ID> (claude)` on separate lines in `chitty next --mode work` stderr, with and without `--json`; it fails on the current code.

## Plan

Update property and CLI tests first and verify they fail, then render capped sorted human and owned ticket lines, update the selection guide, run formatting and checks, and commit.

## Notes

### 2026-12-12T19:08:53Z golden-umber-newt

Before the fix both targeted tests fail: property expected 1 owned: TASK-1 (untestable) but got 1 owned; CLI expected separate named lines but got 1 human, 1 owned. The current label list and property already omit a separate untestable reason.

### 2026-12-12T19:27:11Z sunny-teal-otter

Reviewed: Complete diff inspected; make check and make test passed (1990 tests, 759 subtests).
1: pass - Property covers capped human and owned lists, ordering and varying facts, modes and owner. Applying the test diff to the merge base and running pytest failed: expected 1 owned: TASK-1 (untestable), got 1 owned; it passes on the branch.
2: pass - CLI test checks plain and JSON stderr. The same base pytest run failed: expected separate named human and owned lines, got 1 human, 1 owned; it passes on the branch.

## Summary

Idle summaries now list sorted, capped human and owned tickets, including owners; documentation and property and CLI tests updated. Both tests failed before the fix. make check, make test and make thorough passed.

## History

- 2026-11-22T13:57:51Z friendly-jade-stoat → backlog
- 2026-11-22T13:57:52Z friendly-jade-stoat: changed notes
- 2026-11-30T20:29:54Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:43Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:45Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:42:46Z plan-loop: changed owner
- 2026-12-02T14:42:46Z plan-loop to-plan → planning
- 2026-12-02T14:44:07Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T14:44:07Z plan-loop planning → cold-read
- 2026-12-02T14:44:55Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:45:03Z plan-loop cold-read → to-approve
- 2026-12-02T14:45:15Z plan-loop: changed description
- 2026-12-02T22:42:09Z human: changed owner, notes
- 2026-12-02T22:42:09Z human to-approve → backlog
- 2026-12-11T23:45:52Z witty-amber-marten: changed notes
- 2026-12-11T23:45:52Z witty-amber-marten backlog → to-plan
- 2026-12-12T10:58:39Z plan-loop: changed owner
- 2026-12-12T10:58:39Z plan-loop to-plan → planning
- 2026-12-12T10:59:47Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:00:05Z plan-loop: changed acceptance criteria
- 2026-12-12T11:00:06Z plan-loop planning → cold-read
- 2026-12-12T11:00:30Z plan-loop: cold read
- 2026-12-12T11:00:31Z plan-loop cold-read → planning
- 2026-12-12T11:00:36Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-12T11:00:36Z plan-loop planning → to-approve
- 2026-12-12T11:15:40Z human to-approve → todo
- 2026-12-12T17:05:53Z lively-bronze-quail: changed owner
- 2026-12-12T19:05:45Z golden-umber-newt todo → doing
- 2026-12-12T19:08:03Z golden-umber-newt: ran work with agent_command
- 2026-12-12T19:08:14Z golden-umber-newt: wrote the plan
- 2026-12-12T19:08:53Z golden-umber-newt: changed notes
- 2026-12-12T19:19:01Z golden-umber-newt: changed summary
- 2026-12-12T19:21:05Z golden-umber-newt: changed owner
- 2026-12-12T19:21:05Z golden-umber-newt doing → review
- 2026-12-12T19:24:22Z sunny-teal-otter: ran review with agent_command
- 2026-12-12T19:27:11Z sunny-teal-otter: changed notes; ticked acceptance criteria
- 2026-12-12T19:27:11Z sunny-teal-otter review → done
