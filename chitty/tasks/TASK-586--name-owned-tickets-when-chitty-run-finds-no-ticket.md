---
title: Name owned tickets when `chitty run` finds no ticket
status: planning
labels:
  - epic:TASK-10153
  - owner:plan-loop
created: 2026-11-22
---

## Description

`chitty run --loop` waits without saying which tickets it is skipping. In taidy, a `review` ticket owned by `claude` and a `doing` ticket owned by `human` sat for over 30 minutes; the person had to find the owners by hand. Since TASK-490, the empty-queue message gives counts such as `1 human, 1 owned`, but not which tickets or owners.

Change `empty_queue_summary` in `src/chitty/selection.py` so its `human` and `owned` reasons name the tickets. `chitty next` and `chitty run` both print this summary, so both change. The lines, each only when its count is non-zero, are in this order:

1. `N waiting: ...` (unchanged)
2. `N human: TASK-4, TASK-7`
3. `N owned: TASK-21 (claude), TASK-30 (opus)`
4. the remaining counts, comma-separated as now: `running`, `untestable`, `not owned by X`, `broken dependency`, `conflict`

Each of lines 2 and 3 lists its own tickets in `TaskId` order, at most `MAX_EMPTY_QUEUE_BLOCKERS`, then `, and N more` for that line's rest. With `--owner X` there is no `owned` reason (other owners' tickets count as `not owned by X`), so no `owned` line.

Also update the empty-queue bullet in `docs/plan/next-action-and-runner.md` to describe these lines, and fix its stale claim that plain runs "still take owned `review` tickets": they skip owned tickets at every active status (`tests/test_next.py::TestNext::test_owner_filter_reserves_work_and_review`). No criterion checks the doc.

Out of scope: clearing an owner automatically when an agent returns a ticket to `review`. Owners are set on purpose (TASK-197), so the fix is to show them, not remove them.

## Acceptance Criteria

- [ ] `tests/test_property_next.py::TestPropertyNext::test_empty_queue_summary_properties` builds its expected text in the line order of the Description, naming `human` and `owned` tickets in `TaskId` order with the per-line cap, and with the owner in parentheses for `owned`. Hypothesis varies ticket facts, modes and `--owner`; the test fails on the current code.
- [ ] `tests/test_next.py::TestNext::test_next_explains_empty_queue_on_stderr` expects `1 human: <ID>` and then `1 untestable` on separate lines in `chitty next --mode work` stderr, with and without `--json`; it fails on the current code.

## Notes

### 2026-12-02T22:42:09Z human

Sent back to backlog from planning. Planner's summary:

When `chitty next` or `chitty run` finds no ticket, the empty-queue summary will name the skipped tickets owned by `human` or by an agent, with the owner. Today it only gives counts such as `1 human, 1 owned`. In taidy, this left two tickets sitting for over 30 minutes until someone found their owners by hand. The change is in `empty_queue_summary` in `src/chitty/selection.py`, covered by its existing property test and a CLI test.

### 2026-12-11T23:45:52Z witty-amber-marten

Backlog triage 2026-12-11, agreed with the person: still not done (`empty_queue_summary` in `src/chitty/selection.py` prints counts only). Refresh the plan against the owner-labels work (`TASK-10390`), which changes what counts as `owned` and `untestable`.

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
