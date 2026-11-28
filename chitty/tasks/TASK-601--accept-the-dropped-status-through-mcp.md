---
title: Accept the `dropped` status through MCP
status: done
labels:
  - epic:TASK-599
depends_on:
  - TASK-599
  - TASK-652
  - TASK-653
created: 2026-11-22
---

## Description

`TASK-599` added `dropped` to `chitty.model.STATUSES` and `Frontmatter.status`, and `TASK-652` / `TASK-653` enforce its drop and add rules in `src/chitty/store.py`. `src/chitty/mcp.py` still defines `Status` (lines 34–45) without `"dropped"`, so Pydantic schema validation rejects `status="dropped"` on the MCP `edit`, `list`, and `add` tools before `store.py` runs.

Change in `src/chitty/mcp.py`:

- Append `"dropped"` to the `Status` `Literal` (matching `chitty.model.STATUSES`). No tool-body changes are needed: `edit`, `list`, and `add` already delegate to `store.py` and `matches`.

Tests in `tests/test_mcp.py` (`TestMcp`):

- Assert `typing.get_args(Status) == STATUSES` so the MCP `Status` literal stays in sync with `chitty.model.STATUSES`.
- `edit`: `call("edit", id="1", status="dropped", summary="Superseded")` sets `status: dropped` and writes the summary; without a summary, it raises `ToolError` matching `dropping TASK-1 needs a --summary saying why` and leaves the file byte-identical.
- `list`: after dropping a ticket via MCP `edit`, `call("list", status=["dropped"])` returns it and matches `self.json("list", "-s", "dropped")`, while default `call("list")` omits it.
- `add`: `call("add", title="...", description="x", status="dropped")` passes MCP schema validation and raises `ToolError` matching `create the ticket, then drop it with chitty edit -s dropped --summary` without creating a file.

No property test: small fixed status set checked against `STATUSES` and fixed MCP passthrough cases (`edit`, `list`, `add`).

Out of scope: changing `store.py` drop rules (`TASK-652`, `TASK-653`, `TASK-654`), MCP `archive` behaviour, and CLI commands.

## Acceptance Criteria

- [x] `tests/test_mcp.py` adds the `Status` sync check (`typing.get_args(Status) == STATUSES`) and the MCP `edit`, `list`, and `add` cases for `status="dropped"` described above; every new test fails before the `Status` change and passes after it
- [x] Regression tests: existing tests in `tests/test_mcp.py` and `make check` pass

## Plan

Add focused MCP status synchronization and dropped-status passthrough tests, verify each fails before the fix, append dropped to the MCP literal, then format and run the full checks.

## Notes

Before the fix, all five new tests failed: the status literal differed and MCP validation rejected dropped; after correcting the add test setup, it too failed on schema validation. After the fix, all 23 MCP tests pass.

Reviewed:
1: pass - The five new MCP tests pass; applying the test diff to merge-base f0429273a and running pytest on those tests produced 5 failures: status tuple mismatch and dropped rejected by MCP validation.
2: pass - .venv/bin/python -m pytest -q tests/test_mcp.py: 23 passed; make check: 1384 passed, 745 subtests passed.

## Summary

Added dropped to the MCP status schema and covered synchronization, edit, list and add behavior. All five new tests failed before the fix; MCP tests and make check pass.

## History

- 2026-11-22T22:12:53Z plucky-umber-wren → backlog
- 2026-11-27T11:01:49Z eager-bronze-dormouse backlog → planning
- 2026-11-27T11:04:20Z eager-bronze-dormouse: changed dependencies, parent, description, acceptance criteria
- 2026-11-27T11:04:20Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T11:07:42Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T11:07:42Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T11:07:54Z eager-bronze-dormouse planning → todo
- 2026-11-28T00:12:03Z honest-ebony-vole todo → doing
- 2026-11-28T00:13:58Z honest-ebony-vole: wrote the plan
- 2026-11-28T00:14:30Z honest-ebony-vole: changed notes
- 2026-11-28T00:16:17Z honest-ebony-vole: changed summary
- 2026-11-28T00:17:59Z honest-ebony-vole doing → review
- 2026-11-28T00:22:51Z lively-ebony-badger: changed notes; ticked acceptance criteria
- 2026-11-28T00:22:51Z lively-ebony-badger review → done
