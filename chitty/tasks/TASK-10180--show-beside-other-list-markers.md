---
title: Show 🚧 beside other list markers
status: done
labels:
  - epic:TASK-70
depends_on:
  - TASK-10174
created: 2026-12-01
moved_from: TASK-GTCWSN
---

## Description

`chitty list` shows one marker per ticket, and `🚧` (a chain end that others wait on) loses to every other marker. A ticket that is owned, running, untestable or human (`👤`, `🏃`, `🙋`) never shows `🚧`, even when others wait on it. In `tests/test_list_blockers.py`, `TASK-6` is owned and `doing`, and `TASK-7` waits on it, but its row shows only `👤`. Decided with the person, 2026-12-01: show `🚧` always.

Change:

- Text `chitty list` (`list_` in `src/chitty/cli.py`): add a two-column blocker cell straight after the existing marker cell, shown only when a listed ticket is a blocker. It holds `🚧` or blanks, and appears even when no listed ticket has a marker (then directly after the status and priority cells). The marker cell keeps its own rule (shown only when a listed ticket has a marker). The blocker rule is unchanged: `blocker_marker` in `src/chitty/selection.py`.
- `list_marker` in `src/chitty/store.py` stops returning `🚧`; it returns the skip or dependency marker only. Add a store function that returns `blocker_marker` for one ticket, for example `blocker_reason(repo, stored, blocking) -> str | None`, and call it from the CLI.
- Plain piped output (`TASK-10174`, which this depends on): `blocking` becomes its own field, after the marker field, instead of standing in for the marker. This replaces `TASK-10174`'s rule that `blocking` is the marker for the bare blocker glyph.
- Update the marker text in `README.md` (around line 100), `docs/plan/cli.md` (lines 49 to 55) and `docs/plan/next-action-and-runner.md` (lines 17 to 20): `🚧` no longer has a precedence.

Out of scope: who counts as a blocker, `chitty list --json` (`skipped` is unchanged) and the MCP `list` tool, counts, ordering.

No property test: this moves an existing pure function, already covered by `tests/test_property_blockers.py::test_blocker_markers_follow_rule`, into its own column; example tests cover the wiring.

## Acceptance Criteria

- [x] `tests/test_list_blockers.py::TestListBlockers::test_blockers_are_visible_across_list_filters` expects the blocker cell: for example `TASK-6  🔨 doing  👤  🚧  Owned six`, `TASK-1  📝 plnng      🚧  Blocker one`, and `TASK-5  📝 plnng          No dependent five`. In `tests/test_cli.py::TestAddShowList::test_list_shows_status_glyphs_and_skip_reasons`, every row gains the blank blocker cell and `TASK-1`'s `🚧` moves into it
- [x] Regression test: new `tests/test_list_blockers.py::TestListBlockers::test_no_blocker_cell_without_blockers`: with two `todo` tickets and no dependencies, `chitty list` rows have no blocker cell
- [x] New test `tests/test_list_blockers.py::TestListBlockers::test_plain_output_shows_blocking_field`: with the same fixture, piped `chitty list --all` has a line equal to `TASK-6 Owned six | agent | blocking` and one equal to `TASK-1 Blocker one | blocking`

## Plan

Separate blocker calculation from skip and dependency markers, render independent terminal and piped fields, update the existing fixtures and add coverage for both column presence and absence, then update the marker documentation and run checks.

## Notes

### 2026-12-02T03:34:05Z able-indigo-gannet

Before the fix, the updated terminal fixtures and the new piped-output test all failed: the owned blocker lacked its blocker marker and blocking field. They pass after the change.

### 2026-12-02T03:44:00Z sunny-bronze-marten

Reviewed: Independent blocker output and documentation match the ticket; make check passed (1565 tests).
1: pass - Updated terminal fixture tests pass in make check; applying them to merge-base cf2fbffc0 fails both list-filter and status-glyph assertions on missing blocker cells.
2: pass - Regression test test_no_blocker_cell_without_blockers passes in make check.
3: pass - test_plain_output_shows_blocking_field passes in make check; at merge-base it fails because TASK-6 Owned six | agent lacks | blocking.

## Summary

Terminal lists show a separate blocker column, and piped lists add a blocking field independently of skip markers. Updated documentation and regression coverage; make check passes.

## History

- 2026-12-01T21:52:17Z plan-loop → cold-read
- 2026-12-01T21:52:25Z plan-loop: changed acceptance criteria
- 2026-12-01T21:52:27Z plan-loop: changed acceptance criteria
- 2026-12-01T21:52:29Z plan-loop: changed acceptance criteria
- 2026-12-01T21:52:35Z plan-loop: changed acceptance criteria
- 2026-12-01T21:54:58Z plan-loop: changed description, acceptance criteria
- 2026-12-01T21:54:58Z plan-loop cold-read → planning
- 2026-12-01T21:55:16Z plan-loop planning → cold-read
- 2026-12-01T21:56:14Z plan-loop: changed acceptance criteria
- 2026-12-01T21:56:43Z plan-loop: changed owner
- 2026-12-01T21:56:43Z plan-loop cold-read → to-approve
- 2026-12-01T21:56:58Z plan-loop: renumbered from TASK-GTCWSN
- 2026-12-01T22:00:24Z human: changed owner
- 2026-12-01T22:00:24Z human to-approve → todo
- 2026-12-02T03:30:33Z able-indigo-gannet todo → doing
- 2026-12-02T03:32:57Z able-indigo-gannet: wrote the plan
- 2026-12-02T03:34:05Z able-indigo-gannet: changed notes
- 2026-12-02T03:36:24Z able-indigo-gannet: changed summary
- 2026-12-02T03:38:28Z able-indigo-gannet doing → review
- 2026-12-02T03:44:00Z sunny-bronze-marten: changed notes; ticked acceptance criteria
- 2026-12-02T03:44:00Z sunny-bronze-marten review → done
