---
title: Let `chitty inbox --pull` import one suggestion
status: done
labels:
  - epic:TASK-635
created: 2026-11-21
---

## Description

`chitty inbox --pull` imports every waiting suggestion; nothing imports just one. On 2026-11-20 the owner wanted one of about 18 suggestions as a ticket, and the agent had to copy what `pull` does by hand and delete the suggestion file from the inbox directory.

Each suggestion already has an ID: `chitty inbox` prints it first on each line, `chitty inbox --json` gives it as `id`, and `chitty suggest PROJECT --withdraw ID` accepts it (`suggestion_id` and `parse_suggestion_id` in `src/chitty/inbox.py`).

Change:

- `inbox.pull(repo, ids)` in `src/chitty/inbox.py`: `ids` is a required sequence of suggestion IDs, each parsed with `parse_suggestion_id`; an empty sequence means all waiting suggestions (today's behaviour). Update the existing callers, including those in `tests/test_inbox.py` and `tests/test_property_inbox.py`, to pass `()`. Repeated IDs count once (remove them before claiming). With IDs, claim only those files with a new helper beside `claim()`, which silently skips vanished files: if any ID is invalid or not waiting, including one another puller claimed first, raise `ChittyError` naming that ID before creating any ticket, and release the claims already taken. Then import exactly as a full pull does (backlog status, `Suggestion origin:` note, one commit, claim-then-delete).
- CLI: `chitty inbox` in `src/chitty/cli.py` gains a repeatable `--id ID` option that needs `--pull` (a usage error without it): `chitty inbox --pull --id A --id B` imports only A and B; with no `--id`, Click gives `()`, which imports all. `--pull` stays a plain flag, so plain `chitty inbox --pull` still imports all and its existing guards are unchanged. Update the option help and the README `chitty inbox --pull` line.
- MCP: the `inbox` tool in `src/chitty/mcp.py` gains `ids: list[str] | None = None`, which needs `pull=true` (a `ChittyError` without it); it passes `ids or ()` to `inbox.pull`. Update the tool description, which today says pull imports all.

Out of scope: short prefixes of the ID (agents copy the full ID from the listing), and observations.

## Acceptance Criteria

- [x] `tests/test_property_inbox.py::TestInboxProperties::test_pull_selected_ids_imports_only_those`, a Hypothesis property test, passes: for 1–5 waiting suggestions and any non-empty list of their IDs (repeats allowed), `pull(repo, ids)` returns one ticket per distinct chosen ID with the chosen titles, and `list_waiting` still lists exactly the unchosen ones. Adding one ID that is not waiting raises `ChittyError`, creates no ticket and leaves every suggestion waiting.
- [x] `tests/test_cli.py::TestInbox::test_inbox_pull_with_ids` passes: with two waiting suggestions, the `pulled` lines of `chitty inbox --pull --id <first ID>` equal exactly `["pulled TASK-1"]` and `chitty inbox` still lists the second; `chitty inbox --id <second ID>` without `--pull` exits 2; `chitty inbox --pull` then imports the second.
- [x] `tests/test_mcp.py::TestMcp::test_inbox_pull_with_ids` passes: `inbox(pull=True, ids=[<ID>])` imports only that suggestion, and `inbox(ids=[<ID>])` without `pull=True` raises `ToolError`.

## Plan

Validate and deduplicate requested IDs before importing, claim selected suggestions atomically with rollback on missing IDs, and expose selection through CLI and MCP. Add property and frontend tests, update callers and help, then run formatting and checks.

## Notes

### 2026-12-02T14:55:17Z open-violet-kestrel

Reviewed: Selective pulls meet the criteria; make check passed (1590 tests).
1: pass - Property test passes in make check; applying tests to merge-base and running with PYTHONPATH pointing at its src fails with TypeError: pull takes 1 positional argument but 2 were given.
2: pass - CLI test passes in make check; the same merge-base test fails with No such option --id.
3: pass - MCP test passes in make check; the same merge-base test fails because ToolError was not raised.

## Summary

Added selective inbox pulls by repeatable CLI IDs and MCP ids, with atomic claim rollback and deduplication. Property, CLI and MCP coverage added; make check passes.

## History

- 2026-11-21T07:57:56Z nimble-umber-gannet → backlog
- 2026-11-21T07:57:57Z nimble-umber-gannet: changed notes
- 2026-11-30T20:31:10Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:15Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:59:31Z plan-loop: changed owner
- 2026-12-01T23:59:31Z plan-loop to-plan → planning
- 2026-12-02T00:00:21Z plan-loop: replaced notes; changed description
- 2026-12-02T00:00:27Z plan-loop: changed acceptance criteria
- 2026-12-02T00:00:27Z plan-loop planning → cold-read
- 2026-12-02T00:01:22Z plan-loop: changed description, acceptance criteria
- 2026-12-02T00:02:15Z plan-loop: changed description, acceptance criteria
- 2026-12-02T00:02:15Z plan-loop cold-read → planning
- 2026-12-02T00:02:20Z plan-loop planning → to-approve
- 2026-12-02T11:10:32Z human: changed owner
- 2026-12-02T11:10:32Z human to-approve → todo
- 2026-12-02T14:40:26Z lively-dusky-vole todo → doing
- 2026-12-02T14:43:02Z lively-dusky-vole: wrote the plan
- 2026-12-02T14:46:53Z lively-dusky-vole: changed summary
- 2026-12-02T14:49:07Z lively-dusky-vole doing → review
- 2026-12-02T14:55:17Z open-violet-kestrel: changed notes; ticked acceptance criteria
- 2026-12-02T14:55:17Z open-violet-kestrel review → done
