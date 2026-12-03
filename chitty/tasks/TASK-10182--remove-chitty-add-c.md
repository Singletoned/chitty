---
title: Remove `chitty add -c`
status: done
labels:
  - epic:TASK-262
  - needs-minor
depends_on:
  - TASK-10279
  - TASK-10280
created: 2026-12-01
moved_from: TASK-CRTYHV
---

## Description

- Part of removing contexts (`TASK-262`). After the two dependencies, `chitty add` is the last command that takes `-c`. This ticket removes it, so new tickets always go in the default context.
- Remove `-c`/`--context` from `chitty add` and delete `context_option` in `src/chitty/cli.py` (keep `_complete_context`: `chitty move` uses it). Remove the `context` parameter from the MCP `add` tool in `src/chitty/mcp.py`. Drop the `name` argument of `resolve_add_target` in `src/chitty/store.py`. Keep the `random_ids` check in `chitty add`, which now reads the default context; `TASK-10185` removes it.
- A ticket for the person is made with `--owner human`: it is an ordinary `TASK-` ticket in the default context, as decided in `TASK-262`. In `src/chitty/roles/plan.md` and `src/chitty/roles/review.md`, replace `-c human` with `--owner human`, and in `tests/test_cli.py` change the copy of that guide text. The guides do not grow.
- Tests still passing `-c` to `add`, all about `add -c` or random IDs:
  - In tests that add to the `backlog` context, replace the config line `default_context = "tasks"` with `default_context = "backlog"` (a top-level line, not appended) for that test only, then use a plain `add`. These are the `add_backlog` tests, `test_raises_when_no_number_is_free`, `test_todo_add_is_backlog_and_edit_cannot_promote_it` and `test_move_to_tasks_promotes_backlog_and_rewrites_references` in `tests/test_backlog_context.py`; the `backlog` cases of `test_add_dropped_is_refused` and `test_backlog_ticket_cannot_be_dropped` in `tests/test_status_dropped.py`; `test_random_context_stays_numeric_off_main` in `tests/test_provisional_ids.py`; and the `Next` ticket of `test_order_check_and_add_ignore_alphanumeric_for_allocation` in `tests/test_alphanumeric_ids.py`.
  - Where one of those also adds a `tasks` ticket, write it with `ticket_file` from `tests/support.py`, or switch the line back first; drop the `TASK-1` assertion from `test_add_gives_a_random_number`. Other tests in those files keep `tasks` as the default. `test_plain_add_in_a_linked_worktree_uses_default_context` drops its `human` add.
  - In `tests/test_cli.py`, `test_add_errors` drops its `no context` check, and `test_contexts_file_warns_and_cannot_target_another_repo` uses a plain `add` that exits 0 and still warns `contexts.toml is ignored`.
- Both dependencies have landed when this starts, so `tests/test_no_context_option.py` exists: add to it.
- Update the `add` docstring, the `-c` bullet in `docs/plan/cli.md`, and in `README.md` the `add -c` comment and the `add ... -c human` example (now `--owner human`).
- Out of scope: `chitty move` (`TASK-10183`), config (`TASK-10185`).
- No property test: one option and one parameter are removed, each tested.

## Acceptance Criteria

- [x] New test `tests/test_no_context_option.py::test_add_has_no_context_option`: `chitty add x -d y -c tasks` exits 2 with `No such option` in the output, and the MCP `add` tool's schema, read as `tests/test_mcp.py` does, has no `context` property. Both halves fail today.
- [x] Regression tests: `make test` passes.

## Plan

Remove context selection from CLI and MCP add, resolve only the default target, update affected tests and guidance, and verify the new rejection and MCP schema before running the full checks.

## Notes

### 2026-12-03T16:02:17Z brisk-navy-eel

Before the fix, both new tests failed: CLI add accepted -c and the MCP add schema exposed context.

### 2026-12-03T16:12:41Z kind-silver-wren

Reviewed: complete diff and acceptance criteria.
1: pass - Both new tests pass in make test. Applied tests/test_no_context_option.py changes to a temporary merge-base worktree and ran both tests with pytest; both failed before the fix: CLI exited 0 instead of 2 and MCP schema contained context.
2: pass - make test: 1526 passed, 772 subtests passed.

## Summary

Removed CLI and MCP add context selection; add now uses the default context. Updated guidance and affected tests. Both new tests failed before the change; make check and make test pass (1526 tests, 772 subtests).

## History

- 2026-12-01T22:06:38Z plan-loop → planning
- 2026-12-01T22:06:46Z plan-loop: changed description
- 2026-12-01T22:07:47Z plan-loop: changed labels
- 2026-12-01T22:07:49Z plan-loop planning → cold-read
- 2026-12-01T22:09:41Z plan-loop: changed description
- 2026-12-01T22:11:49Z plan-loop: changed description
- 2026-12-01T22:13:22Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-CRTYHV
- 2026-12-01T22:25:12Z human: changed owner
- 2026-12-01T22:25:12Z human to-approve → todo
- 2026-12-02T03:07:29Z friendly-violet-stoat todo → doing
- 2026-12-02T03:09:46Z friendly-violet-stoat: wrote the plan
- 2026-12-02T03:10:06Z friendly-violet-stoat: changed notes
- 2026-12-02T03:12:43Z friendly-violet-stoat: changed owner, notes
- 2026-12-02T03:12:43Z friendly-violet-stoat doing → to-plan
- 2026-12-03T12:54:47Z plan-loop: changed owner
- 2026-12-03T12:54:47Z plan-loop to-plan → planning
- 2026-12-03T13:00:14Z plan-loop: replaced notes; changed title, dependencies, description, acceptance criteria; wrote the plan
- 2026-12-03T13:00:17Z plan-loop planning → cold-read
- 2026-12-03T13:02:12Z plan-loop: changed description
- 2026-12-03T13:02:12Z plan-loop cold-read → planning
- 2026-12-03T13:02:21Z plan-loop planning → cold-read
- 2026-12-03T13:03:53Z plan-loop: changed description
- 2026-12-03T13:03:53Z plan-loop cold-read → planning
- 2026-12-03T13:04:13Z plan-loop: changed owner
- 2026-12-03T13:04:13Z plan-loop planning → to-approve
- 2026-12-03T14:27:57Z human: changed owner
- 2026-12-03T14:27:57Z human to-approve → todo
- 2026-12-03T15:59:54Z brisk-navy-eel todo → doing
- 2026-12-03T16:01:51Z brisk-navy-eel: wrote the plan
- 2026-12-03T16:02:17Z brisk-navy-eel: changed notes
- 2026-12-03T16:06:01Z brisk-navy-eel: changed summary
- 2026-12-03T16:07:43Z brisk-navy-eel doing → review
- 2026-12-03T16:12:41Z kind-silver-wren: changed notes; ticked acceptance criteria
- 2026-12-03T16:12:41Z kind-silver-wren review → done
