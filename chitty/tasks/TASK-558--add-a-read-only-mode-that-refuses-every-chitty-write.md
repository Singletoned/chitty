---
title: Add a read-only mode that refuses every Chitty write
status: todo
labels:
  - epic:TASK-284
created: 2026-11-22
---

## Description

Tools that should only read tickets (cold readers, reviewers trying a command, dashboards) have no way to stop Chitty writing. A cold reader once ran `chitty archive` in the main checkout and archived 112 tickets.

Add `CHITTY_READ_ONLY`. With `CHITTY_READ_ONLY=1`, any command or MCP tool not in `READ_COMMANDS` refuses before it runs, with `chitty <command> refused: CHITTY_READ_ONLY is set`.

Design:

- `src/chitty/store.py`: add `READ_COMMANDS = frozenset({"check", "guide", "inbox", "list", "mcp", "next", "path", "pull", "show", "summary", "whoami"})` and `require_writable(command: str) -> None`. On each call it reads the variable: unset returns; any other value but `1`, including empty, raises `ChittyError` (`src/chitty/errors.py`) saying `CHITTY_READ_ONLY must be 1 or unset`, for every command; `1` raises the refusal when `command` is not in `READ_COMMANDS`. It is an allowlist: a new command or tool is refused until added.
- CLI (`src/chitty/cli.py`): override `_Group.resolve_command` to call `require_writable(args[0])` before `super().resolve_command`, skipping it when `ctx.resilient_parsing` (shell completion), and to raise `ChittyError` as `click.ClickException`. Running before `super()` means the refusal wins over `get_command` errors such as `require_runner`. `chitty --help` is unaffected; `chitty add --help` is refused too, which is acceptable.
- MCP (`src/chitty/mcp.py`): change `_as_tool(func)` to `_as_tool(name, func)`; its wrapper calls `require_writable(name)` before `func`, inside the existing `try`, so the refusal reaches the client as a `ToolError`.
- `src/chitty/inbox.py`: `pull` calls `require_writable("inbox --pull")` and `dismiss` calls `require_writable("inbox --dismiss")` first, covering CLI `inbox --pull` / `--dismiss` and MCP `inbox` with `pull=true` / `dismiss`.
- `README.md`: document the variable beside `CHITTY_ACTOR`.

Tests use `pytest.mark.parametrize` rather than Hypothesis: the commands and tools are a small fixed set, taken from `cli.commands` and the server's tool list minus `READ_COMMANDS`.

Out of scope: making cold readers set the variable (`TASK-561`); a guard inside `Repo` for direct Python callers.

## Acceptance Criteria

- [ ] `tests/test_read_only.py::TestReadOnlyCli::test_write_commands_refuse`, parametrized over `cli.commands` minus `READ_COMMANDS` (no other arguments), plus `inbox --pull` and `inbox --dismiss x --id <waiting suggestion ID>`. Using the `cli` fixture, first commit a ticket and send a suggestion, then set `CHITTY_READ_ONLY=1`: each command exits non-zero with `chitty <command> refused: CHITTY_READ_ONLY is set`, and `git status --porcelain`, `HEAD` and the inbox files are unchanged.
- [ ] Regression test: `tests/test_read_only.py::TestReadOnlyCli::test_read_commands_change_nothing`: in the same setup under `CHITTY_READ_ONLY=1`, `chitty --help`, `show`, `list`, `next`, `guide`, `path`, `whoami`, `check`, `summary`, `inbox` (listing) and `chitty pull` (the stub) exit as they do without the variable and change nothing checked in criterion 1. `mcp` is left out: it serves until stdin closes.
- [ ] `tests/test_read_only.py::TestReadOnlyCli::test_bad_value_refused`: with `CHITTY_READ_ONLY` set to `yes` and to the empty string, `chitty add example` and `chitty show <existing ID>` both fail with `CHITTY_READ_ONLY must be 1 or unset`, and no ticket is created.
- [ ] `tests/test_read_only.py::TestReadOnlyMcp::test_write_tools_refuse`, parametrized over the MCP tools not in `READ_COMMANDS` plus `inbox` with `pull=true` and with `dismiss` and a waiting suggestion ID. Each call passes valid values for every required parameter (an existing ticket ID where one is needed), so argument validation passes. Under `CHITTY_READ_ONLY=1` each raises `ToolError` containing `refused: CHITTY_READ_ONLY is set`, and the repository and inbox files are unchanged.

## History

- 2026-11-22T09:47:32Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:33Z friendly-jade-stoat: changed notes
- 2026-11-30T20:31:04Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:27Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T11:45:16Z plan-loop: changed owner
- 2026-12-02T11:45:16Z plan-loop to-plan → planning
- 2026-12-02T11:47:21Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-02T11:47:21Z plan-loop planning → cold-read
- 2026-12-05T10:01:32Z mellow-ginger-raven: changed owner, notes
- 2026-12-05T10:01:32Z mellow-ginger-raven cold-read → to-plan
- 2026-12-05T23:38:08Z plan-loop: changed owner
- 2026-12-05T23:38:08Z plan-loop to-plan → planning
- 2026-12-05T23:39:40Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-05T23:39:40Z plan-loop planning → cold-read
- 2026-12-05T23:41:50Z plan-loop: changed description, acceptance criteria
- 2026-12-05T23:41:50Z plan-loop cold-read → planning
- 2026-12-05T23:42:18Z plan-loop planning → cold-read
- 2026-12-05T23:43:31Z plan-loop: changed description, acceptance criteria
- 2026-12-05T23:43:31Z plan-loop cold-read → planning
- 2026-12-05T23:43:34Z plan-loop planning → to-approve
- 2026-12-05T23:58:11Z human: changed owner
- 2026-12-05T23:58:11Z human to-approve → todo
