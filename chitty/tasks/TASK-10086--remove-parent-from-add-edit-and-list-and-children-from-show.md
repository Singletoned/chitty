---
title: Remove `--parent` from `add`, `edit` and `list`, and children from `show`
status: done
labels:
  - needs-minor
depends_on:
  - TASK-10085
created: 2026-11-27
moved_from: TASK-MAXYF2
---

## Description

Second of three (after `TASK-10085`, which migrates every `parent:` to an `epic:<ID>` label): remove the user-facing parts of `parent`, so new tickets group with labels (`chitty add -l epic:<name>`, `chitty list -l epic:<name>`).

- `src/chitty/cli.py`: remove `--parent` from `add`, `edit` and `list`, and the children list in `show` (the `children_of` call).
- `src/chitty/mcp.py`: remove the `parent` parameters from the `add`, `edit` and `list` tools.
- `src/chitty/store.py`: remove `children_of` and anything only it used; remove `parent` from `Edit` and from `add`'s and `list`'s filters if no other caller needs it. Keep `parent` in the model, `check` and renumbering (`TASK-10084` removes them).
- Guides and docs: in `src/chitty/roles/plan.md`, replace ``Use `parent` to group flat IDs.`` with ``Group related tickets with an `epic:<name>` label.``; in `docs/plan/cli.md`, replace the `parent` bullet with that sentence; in `docs/plan/non-goals.md`, ``use `parent` `` becomes ``use an `epic:<name>` label``.

Tests that use the removed options (for example in `tests/test_cli.py`, `tests/test_show_authoritative_children.py`) are deleted or rewritten to use labels. No property: code removal, covered by the existing tests.

Out of scope: the `parent` field itself, its `check` rules and renumbering (`TASK-10084`).

## Acceptance Criteria

- [x] `chitty add`, `edit` and `list` refuse `--parent` as an unknown option, and `chitty show` of a ticket that has a child prints no children line, shown by tests in `tests/test_cli.py` that fail before the change (record both runs in a note)
- [x] The `add`, `edit` and `list` MCP tool schemas have no `parent` property, shown by a test in `tests/test_mcp.py` (using `create_server(...).list_tools()`) that fails before the change
- [x] Regression tests: the remaining tests pass, including the copy-selection tests in `tests/test_show_authoritative_children.py` rewritten without children; `make check` passes

## Plan

Remove parent from CLI and MCP inputs and child display, retaining legacy model and integrity handling. Rewrite affected tests and guides around labels; first verify new CLI and MCP tests fail, then run formatting and checks.

## Notes

Before implementation, focused CLI tests failed because all three options were accepted and show printed children; the MCP schema test failed for all three tools because parent was present.

After implementation, focused CLI and MCP tests pass: 2 passed, 6 subtests passed.

Reviewed:
1: pass - merge-base with branch tests, PYTHONPATH=src python -m pytest tests/test_cli.py::TestAddShowList::test_parent_options_removed_and_show_hides_children -q, failed for all three accepted options and the children line; make check passes the same test on the branch.
2: pass - merge-base with branch tests, PYTHONPATH=src python -m pytest tests/test_mcp.py::TestMcp::test_parent_removed_from_tool_schemas -q, failed for all three schemas; make check passes the same test on the branch.
3: pass - make check: 1397 passed, 753 subtests passed, including copy-selection tests.

## Summary

Removed parent grouping inputs and child display; preserved legacy parent integrity and renumbering. Updated guidance and tests; make check passes (1397 tests).

## History

- 2026-11-27T11:30:06Z mellow-umber-urchin → planning
- 2026-11-27T11:30:49Z mellow-umber-urchin: changed description
- 2026-11-27T11:31:03Z mellow-umber-urchin planning → cold-read
- 2026-11-27T11:32:58Z mellow-umber-urchin: changed acceptance criteria
- 2026-11-27T11:32:58Z mellow-umber-urchin cold-read → planning
- 2026-11-27T11:33:05Z mellow-umber-urchin planning → todo
- 2026-11-27T11:33:32Z mellow-umber-urchin: renumbered from TASK-MAXYF2
- 2026-11-28T09:41:05Z honest-white-adder todo → doing
- 2026-11-28T09:43:03Z honest-white-adder: wrote the plan
- 2026-11-28T09:43:43Z honest-white-adder: changed notes
- 2026-11-28T09:44:00Z honest-white-adder: changed notes
- 2026-11-28T09:47:37Z honest-white-adder: changed summary; ticked acceptance criteria
- 2026-11-28T09:49:19Z honest-white-adder doing → review
- 2026-11-28T09:54:18Z jolly-maroon-eel: changed notes
- 2026-11-28T09:54:18Z jolly-maroon-eel review → done
- 2026-12-06T13:26:55Z plan-loop: changed description
