---
title: Make `chitty path` use the branch's own copy on a `plan/` branch, as `show` does
status: done
labels:
  - bug
depends_on:
  - TASK-602
created: 2026-11-25
moved_from: TASK-N8MC9A
---

## Description

On a `plan/` or `hotfix/` branch, `chitty path <ID>` prints the file name from `main` after the ticket was retitled on the branch, so `chitty check "$(chitty path <ID>)"` fails with `not a task file in any chitty context` (seen 2026-11-24 for TASK-658 and 2026-11-25 for TASK-10027). `chitty show` in the same worktree gives the right path.

Cause: `path` in `src/chitty/cli.py` and the MCP `path` tool in `src/chitty/mcp.py` call `repo.find(...)`, while `show` calls `repo.find_for_show(...)`, which uses the branch's own copy (TASK-10027). Change both `path` commands to call `find_for_show`. Under the rule in `docs/plan/principles.md`, work off `main` reads its own branch's copy.

Test, in `tests/test_planning_worktrees.py`, extending `test_isolated_edit_and_show`: after the retitle, from the plan worktree, `chitty path TASK-1` prints `self.plan / "chitty/tasks/TASK-1--draft-title.md"`, and so does the MCP `path` tool, called as the MCP tests in that file call other tools. Both fail before the change: they print `<plan worktree>/chitty/tasks/TASK-1--first.md` (the worktree root, but `main`'s file name). No property: one fixed Git state.

Out of scope: ticket branches (TASK-10040 changes `find_for_show` there, and `path` follows it) and TASK-494.

## Acceptance Criteria

- [x] The CLI and MCP `path` checks in `test_isolated_edit_and_show` pass, and fail before the change (record it in a note)
- [x] `make check` passes

## Plan

Add CLI and MCP regression checks in the existing planning-worktree test and confirm they fail; route both path commands through find_for_show, then format and run make check.

## Notes

Before the fix, the focused pytest test failed for both CLI and MCP: each returned TASK-1--first.md instead of TASK-1--draft-title.md.

Reviewed: branch-aware lookup matches show for both frontends.
1: pass - focused pytest passed both subtests; applied the test diff to a temporary merge-base worktree and ran PYTHONPATH="$PWD/src" <ticket-worktree>/.venv/bin/pytest -q tests/test_planning_worktrees.py::TestPlanningWorktrees::test_isolated_edit_and_show: both CLI and MCP failed, returning TASK-1--first.md instead of TASK-1--draft-title.md.
2: pass - make check: 1347 passed, 707 subtests passed; ruff and pyright passed.

## Summary

CLI and MCP path now use the same branch-aware lookup as show. Added regression checks for both; both failed before the fix and make check passed.

## History

- 2026-11-25T22:28:41Z calm-ochre-quail → backlog
- 2026-11-25T22:28:43Z calm-ochre-quail: changed notes
- 2026-11-25T22:34:20Z calm-ochre-quail: changed labels, dependencies, notes
- 2026-11-25T22:35:12Z calm-ochre-quail: renumbered from TASK-N8MC9A
- 2026-11-25T23:06:31Z calm-ochre-quail: changed notes
- 2026-11-26T18:02:38Z brisk-bronze-adder: changed notes
- 2026-11-26T18:08:00Z brisk-bronze-adder backlog → planning
- 2026-11-26T18:08:04Z brisk-bronze-adder: replaced notes; changed title, description, acceptance criteria
- 2026-11-26T18:08:04Z brisk-bronze-adder planning → cold-read
- 2026-11-26T18:09:17Z brisk-bronze-adder cold-read → planning
- 2026-11-26T18:09:20Z brisk-bronze-adder: changed description
- 2026-11-26T18:09:20Z brisk-bronze-adder planning → todo
- 2026-11-27T11:10:12Z upbeat-fawn-quail todo → doing
- 2026-11-27T11:15:33Z upbeat-fawn-quail: wrote the plan
- 2026-11-27T11:16:08Z upbeat-fawn-quail: changed notes
- 2026-11-27T11:21:21Z upbeat-fawn-quail: changed summary
- 2026-11-27T11:25:42Z upbeat-fawn-quail doing → review
- 2026-11-27T11:41:44Z nimble-bronze-newt: changed notes; ticked acceptance criteria
- 2026-11-27T11:41:44Z nimble-bronze-newt review → done
