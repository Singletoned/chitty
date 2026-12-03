---
title: Log each MCP tool call to the local call log
status: todo
labels:
  - epic:usage-tracking
depends_on:
  - TASK-10277
created: 2026-12-03
moved_from: TASK-V4HAMK
---

## Description

Log each MCP tool call with `record_call` from `src/chitty/call_log.py`, which `TASK-10277` adds and describes, so both front ends write the same record.

Record in a subclass of `MCPServer` that overrides `call_tool(name, arguments, context=None)`, used by `create_server` in `src/chitty/mcp.py`. The stdio handler and the tests' `call` helper both go through it. Do not use `_as_tool`: the library fills in every default before calling it, so it cannot tell which arguments were given, and it never sees calls whose arguments fail validation.

- `front_end` is `mcp` and `exit_code` is null.
- `command` is the tool name, or null for a tool this server does not register. Public `list_tools()` gives the tools and the arguments each declares (`tests/test_mcp.py` refuses private library names).
- `options` are the names in `arguments` that the tool declares; undeclared names are dropped, because they can hold anything. Required ones such as `id` count.
- `error` is null on success, else the class name of the original exception: the first exception in the `__cause__` chain that is not a `ToolError` (or a subclass), else the outermost. `_as_tool` and the library each wrap once, so one `__cause__` is not enough. The exception still reaches the client unchanged.


Out of scope: the `chitty://guide` resource, a report over the log, and changing `record_call`.

Tests take the `cli` fixture, so they never touch the real log.

## Acceptance Criteria

- [ ] `tests/test_mcp_call_log.py::test_options_logged_without_values`, a Hypothesis property: for any subset of the `edit` tool's arguments, with generated values holding a sentinel, plus undeclared names holding a second sentinel, the last line's `options` is exactly the declared names given, sorted, and neither sentinel is in the log.
- [ ] `tests/test_mcp_call_log.py::test_outcome_logged`, a subtest per row (fixed set): a success (null), `show` of a missing ticket (`ChittyError`), `show` without `id` (`ValidationError`), an unknown tool (null `command`, `ToolError`) and a store function patched to raise `KeyError` (`KeyError`) each log one line with `front_end` `mcp`, null `exit` and that `error`, and the caller gets the same kind of result or exception as before.

## History

- 2026-12-03T12:50:27Z plan-loop → planning
- 2026-12-03T12:51:06Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-03T12:51:13Z plan-loop planning → cold-read
- 2026-12-03T12:53:07Z plan-loop: changed description, acceptance criteria
- 2026-12-03T12:54:20Z plan-loop cold-read → planning
- 2026-12-03T12:54:22Z plan-loop planning → to-approve
- 2026-12-03T12:54:25Z plan-loop: renumbered from TASK-V4HAMK
- 2026-12-03T19:32:35Z human: changed owner
- 2026-12-03T19:32:35Z human to-approve → todo
