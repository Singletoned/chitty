---
title: Add a read-only mode that refuses every Chitty write
status: planning
labels:
  - epic:TASK-284
owner: plan-loop
created: 2026-11-22
---

## Description

On 2026-11-21 a cold-reader subagent probing `chitty archive` with no ID ran it in the main checkout and moved 112 done tickets into `chitty/tasks/archive/` before it was killed. Tools that should only read tickets (cold readers, reviewers trying a command, dashboards) need a guarantee that Chitty will not write.

Add an environment toggle, `CHITTY_READ_ONLY`. When it is `1`, every Chitty command and MCP tool that is not a known read refuses before it touches anything, with the error `chitty <command> refused: CHITTY_READ_ONLY is set`.

Design:

- In `src/chitty/store.py`, add `READ_COMMANDS`, the names that only read: `check`, `guide`, `inbox`, `list`, `mcp`, `next`, `path`, `pull`, `show`, `summary`, `whoami`. Add `require_writable(command: str) -> None`: it returns when the variable is unset or empty, raises `ChittyError` with the refusal above when it is `1`, and raises `ChittyError` saying `CHITTY_READ_ONLY must be 1 or unset` for any other value.
- It is an allowlist, so a new command or tool is refused until someone adds it to `READ_COMMANDS`.
- CLI (`src/chitty/cli.py`): `_Group` calls `require_writable` with the command name for any command not in `READ_COMMANDS`, before the command parses its own arguments. Refused commands include `add`, `edit`, `note`, `archive`, `move`, `renumber`, `fix`, `init`, `run`, `land`, `suggest`, `import` and `cold-read` (it starts an external reader).
- MCP (`src/chitty/mcp.py`): each tool not named in `READ_COMMANDS` calls `require_writable` with its tool name, so the refusal reaches the client as a `ToolError`.
- `inbox --pull` writes. `pull` in `src/chitty/inbox.py` (behind CLI `inbox --pull` and MCP `inbox` with `pull=true`) calls `require_writable("inbox --pull")` first.
- Document the variable in `README.md` beside `CHITTY_ACTOR`.

Out of scope: making cold readers set the variable, and a shell allowlist for readers (`TASK-561`, which waits on this). A guard inside `Repo` for direct Python callers: the front ends share one allowlist, so they cannot diverge.

## Acceptance Criteria

- [ ] `tests/test_read_only.py::TestReadOnlyCli::test_write_commands_refuse`: a Hypothesis property. For a command drawn from `cli.commands` minus `READ_COMMANDS`, and also for `inbox --pull`, run with no other arguments under `CHITTY_READ_ONLY=1` in a Git repository with a committed ticket and a waiting suggestion: the command exits non-zero, its output contains `chitty <command> refused: CHITTY_READ_ONLY is set`, and `git status --porcelain`, `HEAD` and the inbox files are unchanged.
- [ ] `tests/test_read_only.py::TestReadOnlyCli::test_read_commands_change_nothing`: in the same repository under `CHITTY_READ_ONLY=1`, `show`, `list`, `next`, `guide`, `path`, `whoami`, `check`, `summary`, `inbox` and `pull` (with an ID where they need one) exit as they do without the variable and leave `git status --porcelain`, `HEAD` and the inbox files unchanged. A fixed list, not a property: the read commands are a small set named here; `mcp` is left out because it serves until stdin closes.
- [ ] `tests/test_read_only.py::TestReadOnlyCli::test_bad_value_refused`: with `CHITTY_READ_ONLY=yes`, `chitty add example` fails with `CHITTY_READ_ONLY must be 1 or unset` and creates no ticket.
- [ ] `tests/test_read_only.py::TestReadOnlyMcp::test_write_tools_refuse`: a Hypothesis property over the MCP tools not in `READ_COMMANDS`, and `inbox` with `pull=true`: under `CHITTY_READ_ONLY=1`, calling the tool with plausible arguments raises `ToolError` containing `refused: CHITTY_READ_ONLY is set`, and the repository and inbox files are unchanged.

## Notes

### 2026-12-05T10:01:32Z mellow-ginger-raven

Released 2026-12-05 with the person's agreement: the plan-loop session was interrupted during its cold read and left no record, so the ticket sat claimed. The partial plan above is kept; re-check it and cold-read before `todo`.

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
