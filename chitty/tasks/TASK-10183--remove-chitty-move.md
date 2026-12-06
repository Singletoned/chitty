---
title: Remove `chitty move`
status: done
labels:
  - epic:TASK-262
  - needs-minor
depends_on:
  - TASK-10185
created: 2026-12-01
moved_from: TASK-MNPGKV
---

## Description

- Part of removing contexts (`TASK-262`). After `TASK-10185` there is one configured context, so `chitty move` has nothing to move between.
- Remove the `chitty move` command and `_complete_context` from `src/chitty/cli.py` (`TASK-10182`, landed before `TASK-10185`, removes the other user of `_complete_context`), the MCP `move` tool from `src/chitty/mcp.py`, and `Repo.move` and `_replace` (used only by `move`) from `src/chitty/store.py`. Keep `Repo._relocate` and the `moved_from` field, which `chitty renumber` uses.
- `TASK-10185` removes the `chitty edit` refusal that names `chitty move`; if any other message still names it, change it.
- Delete the tests of `chitty move` and `_complete_context` (for example `tests/test_store.py` `test_move_rewrites_references`, and cases in `tests/test_backlog_context.py`, `tests/test_cli.py`, `tests/test_mcp.py`). Remove `chitty move` from `README.md` (including the `chitty renumber` hint that points at it), `docs/plan/cli.md`, `docs/plan/mcp.md`, and any guide in `src/chitty/` that names it.
- Out of scope: `chitty renumber`.
- No property test: this removes a command; the existing renumber tests cover the code it shared.

## Acceptance Criteria

- [x] New test `tests/test_no_move.py::TestNoMove`: `chitty move TASK-1 tasks` fails with output containing `No such command`, and `create_server(...).list_tools()` (as `tests/test_mcp.py` calls it) has no tool named `move`. It fails today.
- [x] Regression tests (must pass): `tests/test_renumber.py`.

## Plan

Add and verify failing CLI and MCP removal tests, remove move and its exclusive helpers and obsolete tests and documentation, then run formatting, checks and renumber regressions.

## Notes

### 2026-12-06T14:32:03Z upbeat-ginger-marten

Decided: stale random-ID edit refusal -> remove it, because single-context configuration makes it unreachable and its message directs users to the removed command.

### 2026-12-06T14:32:22Z upbeat-ginger-marten

Before removal, both tests in tests/test_no_move.py failed: the CLI dispatched move and MCP listed move.

### 2026-12-06T14:40:59Z vivid-pearl-dormouse

Reviewed: Removal matches the ticket and the complete diff was inspected.
1: pass - `pytest tests/test_no_move.py` passes on the branch; in a temporary merge-base worktree with the new test copied in, both tests failed: CLI dispatched move (exit 1 instead of 2), and MCP listed move.
2: pass - `pytest tests/test_renumber.py` passed (included in the combined run: 15 passed, 9 subtests passed). `make check` passed.

## Summary

Removed the move CLI command, MCP tool, store implementation and obsolete completion and documentation. Both new removal tests failed before the change; make check, make test and the renumber regression tests pass.

## History

- 2026-12-01T22:07:42Z plan-loop → planning
- 2026-12-01T22:07:54Z plan-loop planning → cold-read
- 2026-12-01T22:08:41Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:11:51Z plan-loop: changed dependencies, description
- 2026-12-01T22:13:32Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-MNPGKV
- 2026-12-01T22:26:54Z human: changed owner
- 2026-12-01T22:26:54Z human to-approve → todo
- 2026-12-06T14:29:45Z upbeat-ginger-marten todo → doing
- 2026-12-06T14:32:03Z upbeat-ginger-marten: changed notes; wrote the plan
- 2026-12-06T14:32:22Z upbeat-ginger-marten: changed notes
- 2026-12-06T14:35:22Z upbeat-ginger-marten: changed summary
- 2026-12-06T14:37:17Z upbeat-ginger-marten: changed owner
- 2026-12-06T14:37:17Z upbeat-ginger-marten doing → review
- 2026-12-06T14:40:59Z vivid-pearl-dormouse: changed notes; ticked acceptance criteria
- 2026-12-06T14:40:59Z vivid-pearl-dormouse review → done
