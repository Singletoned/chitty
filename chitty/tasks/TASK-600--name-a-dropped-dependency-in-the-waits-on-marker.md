---
title: Name a `dropped` dependency in the waits-on marker
status: todo
labels:
  - epic:TASK-70
depends_on:
  - TASK-599
created: 2026-11-22
---

## Description

A ticket that depends on a `dropped` ticket (`TASK-599`) can never run, because only `done` or archived satisfies a dependency (`_dependency_is_done` in `src/chitty/store.py`). But `chitty list` and `chitty show` mark it `🔗 waits on TASK-1`, the same as a dependency still being built, so nobody sees that it needs re-planning.

Decision (planner, 2026-12-02): keep such a ticket blocked, so it never runs on top of abandoned work, and name the dropped dependency so a planner re-plans it or removes the dependency.

Change `dependency_marker` in `src/chitty/selection.py`: write each unfinished dependency whose `DependencyFact.status` is `dropped` as `<reference> (dropped)`, for example `🔗 waits on TASK-1 (dropped), TASK-3`. `_selection_facts` in `src/chitty/store.py` already fills `status` for unfinished dependencies from the ticket copy `repo.find` returns; use that, even though done-ness is read from `main`. Update the marker format at `docs/plan/cli.md` line 79. `skip_reason`, the `chitty list` marker and the `dependencies:` line of `chitty show` (and its JSON and MCP `dependency_marker`) all use `dependency_marker`, so they change with it.

Out of scope: which tickets `chitty next` selects (unchanged), the blocker glyph on the dropped ticket itself, `scripts/release_version.py` (`TASK-10202`), the guides (`TASK-10201`) and archiving (`TASK-10203`).

## Acceptance Criteria

- [ ] `tests/test_property_next.py::TestPropertyNext::test_dependency_marker_matches_independent_expectation` and `::test_untestable_owner_is_owned_skip_reason` (Hypothesis properties): change `facts_strategy`, which today always leaves `DependencyFact.status` as `None`, to draw each dependency's `status` from `None`, `todo`, `doing`, `review` and `dropped`; the expected text adds ` (dropped)` after each dropped unfinished reference. Both fail before the change whenever a dropped dependency is drawn.
- [ ] A new `tests/test_status_dropped.py::TestDroppedStatus::test_show_names_dropped_dependency`: with `TASK-1` dropped and `TASK-2` depending on it (set up as in `test_dropped_dependency_remains_unmet`), `chitty show 2` prints the line `dependencies: 🔗 waits on TASK-1 (dropped)`. Regression tests: `tests/test_status_dropped.py::TestDroppedStatus::test_dropped_dependency_remains_unmet` and `tests/test_show_dependency_marker.py`.

## History

- 2026-11-22T22:09:28Z plucky-umber-wren → backlog
- 2026-11-22T22:49:08Z plucky-umber-wren: changed notes
- 2026-11-30T20:30:59Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:50Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:45:38Z plan-loop: changed owner
- 2026-12-02T14:45:38Z plan-loop to-plan → planning
- 2026-12-02T14:47:50Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T14:47:50Z plan-loop planning → cold-read
- 2026-12-02T14:48:57Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:48:57Z plan-loop cold-read → planning
- 2026-12-02T14:49:03Z plan-loop planning → to-approve
- 2026-12-02T22:44:20Z human: changed owner
- 2026-12-02T22:44:20Z human to-approve → todo
