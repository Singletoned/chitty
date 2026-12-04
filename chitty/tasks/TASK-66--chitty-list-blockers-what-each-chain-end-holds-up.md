---
title: '`chitty list --blockers`: what each chain end holds up'
status: done
labels:
  - epic:TASK-70
depends_on:
  - TASK-565
created: 2026-11-01
---

## Description

Finding out why a ticket is held up means running `chitty show` on each ticket in a chain. `chitty list` marks chain ends with `🚧`, but not what each one holds up or which matters most. Decided with the person, 2026-12-01: a `chitty list` option shows which tickets hold up which others, with counts.

Add `chitty list --blockers` (`list_` in `src/chitty/cli.py`). It lists only tickets for which `blocker_marker` in `src/chitty/selection.py` returns `🚧`, called directly, so a running, owned or conflicted chain end is still listed. The other `list` filters (`-c`, `-s`, `-l`, `--owner`, `--search`, `--all`) still choose which of those are listed. Held-up sets always come from every active ticket: build facts as `blocking_ids_for` in `src/chitty/store.py` does, then use `held_up` and `effective_rank` from `TASK-565`, which this depends on. The priorities passed to `effective_rank` also cover every active ticket.

Text output is a new row format, the same on a terminal or a pipe: ID, the full status word in brackets, the full title (never cut; `list_width` does not apply), then `| holds up <count>: <IDs>`. No glyphs, priority column or labels:

```
TASK-78 [review] Rebuild the map from real coastline data | holds up 2: TASK-67, TASK-80
TASK-82 [review] Filter nearby results by date and distance | holds up 1: TASK-84
```

- The IDs are the ticket's held-up set, sorted by `TaskId` (so `TASK-2` before `TASK-10`). The count is the size of the set.
- Rows are ordered by effective priority rank, then larger held-up set first, then `TaskId`. Status and the `bug` label do not affect the order.
- `--blockers --json` prints a list of objects with exactly the keys `id`, `status`, `title`, `priority` (`null` when unset) and `holds_up` (the sorted IDs), in the same order.
- With no rows, text prints nothing (plus the usual `no tasks:` line on stderr) and `--json` prints `[]`.

Put the row building in a store function in `src/chitty/store.py`; the CLI only formats. Out of scope: the MCP `list` tool, `chitty show`, and the `chitty next` empty-queue summary.

No property test of its own: the set and order come from `TASK-565`'s pure functions, which have property tests; example tests cover filtering and formatting. Add the tests to the existing `TestListBlockers` class. In criteria 1 and 2, chain ends are `planning` and dependents `todo`.

## Acceptance Criteria

- [x] New test `tests/test_list_blockers.py::TestListBlockers::test_blockers_option_lists_chain_ends`: with `TASK-3` and `TASK-4` both waiting on `TASK-2`, and `TASK-2` waiting on `TASK-1`, `chitty list --blockers` prints one line for `TASK-1` ending `| holds up 3: TASK-2, TASK-3, TASK-4`, and no line for `TASK-2`, `TASK-3` or `TASK-4`
- [x] New test `tests/test_list_blockers.py::TestListBlockers::test_blockers_option_order_and_json`: of two chain ends, one at priority `low` holding up a `high` ticket comes before one at `medium` holding up two unset tickets; `chitty list --blockers --json` gives the same order with `holds_up` lists
- [x] New test `tests/test_list_blockers.py::TestListBlockers::test_blockers_option_respects_filters`: `chitty list --blockers -s planning` lists only `planning` chain ends, and their held-up sets still include `todo` dependents

## Plan

Build blocker rows in the store from facts for all active tickets, filter the selected tasks against chain ends, and sort by effective rank, held-up count and ID. Add a dedicated CLI rendering path and example tests for chains, ordering, filters and empty output.

## Notes

### 2026-12-02T03:27:25Z eager-pearl-jay

Reviewed: Full diff inspected; make check passed (1562 tests). Applied the new tests to a temporary merge-base worktree and ran pytest with its src on PYTHONPATH: all three failed with "No such option '--blockers'" without the implementation.
1: pass - test_blockers_option_lists_chain_ends passes in make check and fails at merge base.
2: pass - test_blockers_option_order_and_json passes in make check and fails at merge base.
3: pass - test_blockers_option_respects_filters passes in make check and fails at merge base.

## Summary

Added list --blockers with cross-context transitive impact, effective-priority ordering, filters, and text/JSON output. Verified with make check (1562 tests passed).

## History

- 2026-11-01 → backlog
- 2026-11-11T10:17:06Z vivid-yellowhammer: changed labels
- 2026-11-30T20:30:53Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:44Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:38:15Z sunny-bronze-yellowhammer: replaced notes
- 2026-12-01T16:40:11Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:57:59Z plan-loop: changed owner
- 2026-12-01T16:57:59Z plan-loop to-plan → planning
- 2026-12-01T17:43:09Z plan-loop: changed owner
- 2026-12-01T17:43:09Z plan-loop planning → to-plan
- 2026-12-01T20:04:45Z plan-loop: changed owner
- 2026-12-01T20:04:45Z plan-loop to-plan → planning
- 2026-12-01T21:53:19Z plan-loop: replaced notes; changed title, labels, dependencies, description
- 2026-12-01T21:53:19Z plan-loop planning → cold-read
- 2026-12-01T21:53:29Z plan-loop: changed dependencies
- 2026-12-01T21:53:32Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:34Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:37Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:46Z plan-loop: changed description
- 2026-12-01T21:55:11Z plan-loop: changed description
- 2026-12-01T21:55:11Z plan-loop cold-read → planning
- 2026-12-01T21:55:20Z plan-loop planning → cold-read
- 2026-12-01T21:56:22Z plan-loop: changed description
- 2026-12-01T21:56:46Z plan-loop: changed owner
- 2026-12-01T21:56:46Z plan-loop cold-read → to-approve
- 2026-12-01T22:02:50Z human: changed owner
- 2026-12-01T22:02:50Z human to-approve → todo
- 2026-12-02T03:13:52Z zesty-violet-gannet todo → doing
- 2026-12-02T03:16:17Z zesty-violet-gannet: wrote the plan
- 2026-12-02T03:19:22Z zesty-violet-gannet: changed summary; ticked acceptance criteria
- 2026-12-02T03:21:31Z zesty-violet-gannet doing → review
- 2026-12-02T03:27:25Z eager-pearl-jay: changed notes
- 2026-12-02T03:27:25Z eager-pearl-jay review → done
