---
title: Remove `chitty move`
status: todo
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

- [ ] New test `tests/test_no_move.py::TestNoMove`: `chitty move TASK-1 tasks` fails with output containing `No such command`, and `create_server(...).list_tools()` (as `tests/test_mcp.py` calls it) has no tool named `move`. It fails today.
- [ ] Regression tests (must pass): `tests/test_renumber.py`.

## History

- 2026-12-01T22:07:42Z plan-loop → planning
- 2026-12-01T22:07:54Z plan-loop planning → cold-read
- 2026-12-01T22:08:41Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:11:51Z plan-loop: changed dependencies, description
- 2026-12-01T22:13:32Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-MNPGKV
- 2026-12-01T22:26:54Z human: changed owner
- 2026-12-01T22:26:54Z human to-approve → todo
