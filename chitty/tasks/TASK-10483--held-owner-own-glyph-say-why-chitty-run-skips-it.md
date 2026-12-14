---
title: 'Held owner: own glyph, say why `chitty run` skips it'
status: done
priority: medium
created: 2026-12-12
moved_from: TASK-VKEYNW
---

## Description

`chitty list` shows `👤` for every ticket whose owner holds it, not only for owner `human`. A ticket owned by `antigravity` (a name with no `[agent_commands]` entry) looks like it waits on the person, yet `chitty list --needs-human` leaves it out. In `circuitry` the person could not tell why `chitty run` ignored such tickets, and read chitty's source to find out.

Change `skip_reason` in `src/chitty/selection.py` so `👤` means owner `human` only. Any other owner that holds a ticket gets a new glyph, `HELD_GLYPH = "🔒"`, beside the other glyph constants:

- `👤 human`: owner is `human` (unchanged).
- `🔒 held by <owner>: not in agent_commands`: owner is not `human` and not in `agent_owners`.
- `🔒 held by <owner>`: owner is in `agent_owners` and the ticket is in `review`.
- No owner reason: owner is in `agent_owners` and the ticket is `todo` or `doing` (unchanged; the runner takes it).

The terminal `chitty list` skip column shows the glyph alone; `--json` `skipped` and MCP `list` show the full text. `👤` then agrees with `needs_human`: every ticket marked `👤` is one `--needs-human` lists.

Update the skip-column and `skipped` bullets in `docs/plan/cli.md` and the `chitty list` marks bullet in `docs/plan/next-action-and-runner.md`. Update tests that expect `👤` for non-human owners: `tests/test_cli.py::test_list_marks_nonhuman_owned_work_as_skipped`, `tests/test_list_untestable.py::test_untestable_owner_shows_owned_marker`, `tests/test_list_blockers.py` (the `Owned six` row), and the expected text in `tests/test_property_next.py::test_explicit_owner_is_skip_reason`. Add `HELD_GLYPH` to the list in `tests/test_list_glyphs.py::test_glyphs_are_single_wide_characters`.

Out of scope:
- The `empty_queue_summary` counts (`human`, `owned`): TASK-586 changes them.
- A `chitty check` warning for owners outside `[agent_commands]`: the design lets a person's name hold a ticket, so it would warn on valid tickets. The new text explains the skip instead.
- Owner edits that only reach a ticket's branch copy: that is the general branch-copy rule.

## Acceptance Criteria

- [ ] A Hypothesis property test `tests/test_selection_agent_owner.py::test_held_owner_reason` calls `skip_reason` directly, varying status (`todo`, `doing`, `review`), owner (`human`, a name in `agent_owners`, any other non-empty name) and `agent_owners`, with no lock, conflict or dependency; it checks the reason has the matching form above (or is `None`) and, for these statuses, starts with `👤` exactly when `needs_human(status, owner)` is true, and fails on the current code.
- [ ] `tests/test_cli.py::test_list_shows_status_glyphs_and_skip_reasons` expects `🔒` in the `Owned doing` row and `skipped` equal to `🔒 held by agent: not in agent_commands`; it fails on the current code.
- [ ] Regression tests: `tests/test_list_needs_human.py`, `tests/test_property_next.py`, `tests/test_list_glyphs.py` pass.

## Plan

Add property and CLI expectations first and verify they fail; distinguish human and held-owner reasons in selection, update existing tests and design documentation, then format and run checks and tests.

## Notes

### 2026-12-14T19:36:54Z brisk-white-crane

Before the fix, both requested tests failed: the property produced 👤 0 instead of the held-owner reason, and the CLI showed 👤 instead of 🔒 for Owned doing.

### 2026-12-14T19:46:01Z able-ginger-gannet

Reviewed: implementation and complete diff meet the requirements; make check passed.
1: pass - test_held_owner_reason passes on HEAD; on the merge base with the test applied, pytest failed for todo owner 0: 👤 0 versus 🔒 held by 0: not in agent_commands.
2: pass - test_list_shows_status_glyphs_and_skip_reasons passes on HEAD; on the merge base with the test applied, pytest failed on the Owned doing row: 👤 versus 🔒.
3: pass - pytest -q tests/test_list_needs_human.py tests/test_property_next.py tests/test_list_glyphs.py passed (run together with criteria 1 and 2: 18 passed, 33 subtests passed).

## Summary

Held non-human owners now show 🔒 with an explanatory skip reason; human ownership retains 👤. Added property and CLI coverage and updated documentation. Both new expectations failed before the fix; make check and make test pass (2014 tests).

## History

- 2026-12-12T11:17:52Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:52Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:05Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:05Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-VKEYNW
- 2026-12-12T11:51:56Z plan-loop: changed owner
- 2026-12-12T11:51:56Z plan-loop to-plan → planning
- 2026-12-12T11:53:40Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T11:53:48Z plan-loop planning → cold-read
- 2026-12-12T11:54:13Z plan-loop: cold read
- 2026-12-12T11:54:14Z plan-loop cold-read → planning
- 2026-12-12T11:54:30Z plan-loop: replaced notes
- 2026-12-12T11:54:38Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:54:42Z plan-loop planning → cold-read
- 2026-12-12T11:55:17Z plan-loop: cold read
- 2026-12-12T11:55:18Z plan-loop cold-read → planning
- 2026-12-12T11:55:28Z plan-loop planning → to-approve
- 2026-12-14T11:58:06Z human to-approve → todo
- 2026-12-14T18:24:08Z zesty-ochre-toad: changed owner
- 2026-12-14T19:34:00Z brisk-white-crane todo → doing
- 2026-12-14T19:36:18Z brisk-white-crane: ran work with agent_command
- 2026-12-14T19:36:34Z brisk-white-crane: wrote the plan
- 2026-12-14T19:36:54Z brisk-white-crane: changed notes
- 2026-12-14T19:39:57Z brisk-white-crane: changed summary
- 2026-12-14T19:41:58Z brisk-white-crane: changed owner
- 2026-12-14T19:41:58Z brisk-white-crane doing → review
- 2026-12-14T19:45:05Z able-ginger-gannet: ran review with agent_command
- 2026-12-14T19:46:01Z able-ginger-gannet: changed notes
- 2026-12-14T19:46:01Z able-ginger-gannet review → done
