---
title: Remove `list -c` and other context filters
status: todo
labels:
  - epic:TASK-262
  - needs-minor
created: 2026-12-03
moved_from: TASK-NNAGXX
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10182`.
- Remove the `-c`/`--context` option from `chitty list`, `chitty check` and `chitty fix`, and `--context` from `chitty import backlog-md` (all in `src/chitty/cli.py`). Remove the `context` parameter from the MCP `list`, `check` and `fix` tools in `src/chitty/mcp.py`.
- Each command then always does what it does today without the option: `import backlog-md` uses `default_context`; the CLI `list`, `check` and `fix` use `repo.discovered_contexts()`, and their MCP tools use `repo.contexts()`.
- Keep `context_option` (still used by `chitty add` until `TASK-10182`) and `_complete_context` (also used by `chitty move`).
- Tests that use `list -c`:
  - `test_list_defaults_to_active_tasks_in_all_contexts` in `tests/test_cli.py`: delete the `list -c` assertion; the plain `list` assertion above it covers it.
  - `test_list` in `tests/test_cli.py`: make the empty `list` with a status no ticket has, such as `-s blocked`, and change the `no tasks: contexts=...; statuses=...` message to match.
  - `test_other_filters_apply` in `tests/test_list_needs_human.py`: delete the `Needle other context` ticket, the `-c tasks` filter and "context" from the docstring.
  - `test_order_check_and_add_ignore_alphanumeric_for_allocation` in `tests/test_alphanumeric_ids.py`: list without `-c`.
- No test uses the option with `check`, `fix` or `import`.
- Update the MCP `list` and `check` tool descriptions, the `check` and `list` help text in `cli.py`, `README.md` (`repeat -c or -s`) and the `list` bullet in `docs/plan/cli.md` (`-c` and `-s` narrow).
- The new tests take the `cli` fixture.
- Out of scope: `chitty add` and the MCP `add` tool (`TASK-10182`), `chitty move` (`TASK-10183`).
- No property test: this removes options from a small fixed set of commands, each listed and tested.

## Acceptance Criteria

- [ ] New test `tests/test_no_context_option.py::test_commands_have_no_context_option`: `chitty list -c tasks`, `chitty check -c tasks`, `chitty fix -c tasks` and `chitty import backlog-md --context tasks` each exit 2 with `No such option` in the output. It fails today.
- [ ] New test `tests/test_no_context_option.py::test_tools_have_no_context_parameter`: the schemas of the MCP `list`, `check` and `fix` tools, read as `tests/test_mcp.py` does (`create_server(...).list_tools()`), have no `context` property. It fails today.
- [ ] Regression tests: `make test` passes.

## History

- 2026-12-03T13:00:05Z plan-loop → planning
- 2026-12-03T13:00:19Z plan-loop planning → cold-read
- 2026-12-03T13:02:07Z plan-loop: changed description
- 2026-12-03T13:02:07Z plan-loop cold-read → planning
- 2026-12-03T13:02:16Z plan-loop planning → cold-read
- 2026-12-03T13:03:56Z plan-loop cold-read → planning
- 2026-12-03T13:04:07Z plan-loop: changed owner
- 2026-12-03T13:04:07Z plan-loop planning → to-approve
- 2026-12-03T13:04:15Z plan-loop: renumbered from TASK-NNAGXX
- 2026-12-03T15:19:50Z human: changed owner
- 2026-12-03T15:19:50Z human to-approve → todo
