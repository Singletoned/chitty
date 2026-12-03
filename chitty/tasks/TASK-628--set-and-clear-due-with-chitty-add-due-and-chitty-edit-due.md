---
title: Set and clear `due` with `chitty add --due` and `chitty edit --due`
status: todo
labels:
  - epic:TASK-619
depends_on:
  - TASK-626
created: 2026-11-23
---

## Description

`chitty add --due DATE` and `chitty edit --due DATE` set a ticket's `due` date; `chitty edit --due ''` removes it, as `--priority ''` does. The MCP `add` and `edit` tools take the same `due` argument (an ISO string; `''` removes on `edit`). Part of the due-date epic (`TASK-619`).

What already exists (`TASK-626`): the `due` frontmatter key, and `Task.with_field("due", value)` in `src/chitty/model.py`, which accepts a `date` or an ISO string and raises `TaskError` (a `ChittyError`) for a malformed or impossible date, for example `due: '01-12-2026' is not an ISO 8601 date (YYYY-MM-DD)`. `chitty show` already prints `due:` because `_format` in `src/chitty/cli.py` prints every frontmatter key. No new validation is needed: both paths call `with_field` before writing anything.

Changes:

- `Edit` in `src/chitty/store.py`: a `due: str | None = None  # "" removes` field. `Edit.apply` calls `task.with_field("due", self.due or None)`; `_history_action` adds `"due"` to its changes.
- `Repo.add` needs no change: it passes `fields` to `new_task`, which calls `with_field` for each key.
- `src/chitty/cli.py`: `--due` on `add` (put `"due": due` in `fields`) and on `edit` (pass `due=due` to `Edit`), with help `ISO date (YYYY-MM-DD)` and, on `edit`, `; '' unsets.`
- `src/chitty/mcp.py`: a `due: str | None = None` argument on the `add` and `edit` tools, passed the same way; add `due` to the `edit` tool's `'' unsets` list in its description.

`--due ''` on `add` (CLI or MCP) is refused like any malformed date (`due: '' is not an ISO 8601 date (YYYY-MM-DD)`); this falls out of `with_field` with no extra code.

Tests go in `tests/test_due_date.py` as pytest functions taking the `cli` fixture from `tests/conftest.py` (it changes into the repository, which the MCP `call` helper needs). Call MCP tools with `call` from `tests/test_mcp.py`, or from `tests/support.py` if `TASK-627` has moved it there; MCP errors arrive as `ToolError` with the bare message, so assert `pytest.raises(ToolError, match=r"^due: ")`. Hypothesis examples share the one fixture repository, so each example checks only the tickets it created.

Out of scope: showing or filtering `due` in `chitty list` (`TASK-627`), `chitty next` ordering, accepting dates in any format other than `YYYY-MM-DD`.

## Acceptance Criteria

- [ ] A new Hypothesis property test `tests/test_due_date.py::test_add_and_edit_set_due` passes: for two dates drawn from `st.dates(min_value=date(2000, 1, 1), max_value=date(2099, 12, 31))`, `chitty add --due DATE` and the MCP `add` tool with `due` each create a ticket whose `due` in `chitty show <ID> --json` is the first date; `chitty edit <ID> --due DATE2` and the MCP `edit` tool with `due` change it to the second; and `chitty edit <ID> --due ''` and the MCP `edit` tool with `due=""` remove it, so the file has no `due:` line. Without the change it fails because `--due` is an unknown option.
- [ ] A new test `tests/test_due_date.py::test_malformed_due_is_refused` passes: for each of `01-12-2026`, `2026-02-30` and `''`, `chitty add --due` and the MCP `add` tool fail with a message starting `due: ` and leave the number of files in `chitty/tasks` unchanged; for `01-12-2026` and `2026-02-30`, `chitty edit <ID> --due` and the MCP `edit` tool fail the same way and leave that ticket's file byte-for-byte unchanged.
- [ ] Regression tests: `tests/test_due_date.py` and `tests/test_mcp.py` still pass.

## History

- 2026-11-23T10:39:57Z witty-russet-gannet → backlog
- 2026-12-01T16:41:54Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T22:49:54Z plan-loop: changed owner
- 2026-12-02T22:49:54Z plan-loop to-plan → planning
- 2026-12-02T22:50:52Z plan-loop: changed description, acceptance criteria
- 2026-12-02T22:50:52Z plan-loop planning → cold-read
- 2026-12-02T22:52:02Z plan-loop: changed description, acceptance criteria
- 2026-12-02T22:52:02Z plan-loop cold-read → planning
- 2026-12-02T22:52:12Z plan-loop planning → to-approve
- 2026-12-03T10:41:08Z human: changed owner
- 2026-12-03T10:41:08Z human to-approve → todo
