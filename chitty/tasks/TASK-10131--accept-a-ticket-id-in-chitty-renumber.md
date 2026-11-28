---
title: Accept a ticket ID in `chitty renumber`
status: done
created: 2026-11-28
moved_from: TASK-MJRB5A
---

## Description

`chitty renumber` takes only a path (`click.Path` in `src/chitty/cli.py`; MCP `renumber(path)` in `src/chitty/mcp.py`). Agents pass the ID first: in circuitry, `chitty renumber CIRCUIT-K7FYQE` failed with "not a task file", and a path from `chitty path` was needed. The person decided (2026-11-28) that an ID makes more sense than a path.

Change: the argument becomes `TICKET`, an ID or a path. New `Repo.renumber_target(text: str) -> Path` in `src/chitty/store.py`, used by both front ends before `Repo.renumber`:

- Text containing no `/` that `Repo.resolve` accepts (`TASK-13`, `TASK-K7FYQE`, bare `13`) is an ID, whatever files the current directory holds. Look in the ID's context directory, active and archive, the scope `Repo.renumber` already uses for files sharing an ID. One file: return it. Several: raise `ChittyError("<id> is used by more than one file: <paths>; pass one path")`. None: raise `ChittyError("no task <id>")`.
- Any other text is a path and is returned unchanged, so today's path behaviour and errors stay (`not a task file in a context of this repository`).

Update the `renumber` help text and the MCP parameter description to say ID or path. Out of scope: bare `chitty renumber`, which is unchanged.

## Acceptance Criteria

- [x] In `tests/test_renumber.py`, using `build_provisional_repo` from `tests/test_renumber_provisional.py` on a branch: `chitty renumber <its ID>` and the MCP `renumber` tool given the ID each renumber the ticket exactly as passing its path does (same new ID, file and commit subject). Put the MCP case next to `test_mcp_tool_matches_the_cli_json`.
- [x] In `tests/test_renumber.py`, using `SharedIdFixture`: `chitty renumber <shared ID>` exits non-zero with `is used by more than one file`, and an unknown ID such as `TASK-999` exits non-zero with exactly `no task TASK-999`; neither changes any file.
- [x] Regression tests: the path cases in `tests/test_renumber.py` (including the `not a task file in a context` errors) and `tests/test_renumber_provisional.py` pass; update only the help-text assertion in `tests/test_renumber.py` to the new wording.

## Plan

Resolve ID-shaped targets against active and archived context files in the store, retaining path behavior otherwise; route CLI and MCP through it and test equivalent renumbering and refusal cases.

## Notes

Before the fix, the new shared-ID and provisional-ID tests failed: CLI and MCP treated IDs as paths.

Full check exposed a test comparison crossing a one-second history timestamp boundary; normalized only the renumber history timestamp.

Reviewed: ID and path renumbering are consistent; checks passed.
1: pass - make check passed; pytest tests/test_renumber.py::TestRenumberProvisionalId::test_cli_and_mcp_ids_match_path on the merge base with branch tests failed for both CLI and MCP with not a task file.
2: pass - make check passed; pytest tests/test_renumber.py::TestRenumber::test_id_errors_leave_files_unchanged on the merge base failed for the shared ID, and with that first assertion removed failed for TASK-999, both returning not a task file instead.
3: pass - make check passed, including both renumber test files and path error cases.

## Summary

CLI and MCP renumber accept unique ticket IDs or paths; ambiguous IDs list matching files and missing IDs fail without changes. Tests compare ID and path results and cover errors and archived bare IDs. make check passed.

## History

- 2026-11-28T19:43:35Z mellow-pearl-adder → cold-read
- 2026-11-28T19:43:44Z mellow-pearl-adder: changed labels, acceptance criteria
- 2026-11-28T19:44:42Z mellow-pearl-adder cold-read → planning
- 2026-11-28T19:44:44Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T19:44:44Z mellow-pearl-adder planning → todo
- 2026-11-28T19:45:14Z mellow-pearl-adder: renumbered from TASK-MJRB5A
- 2026-11-28T23:28:42Z tidy-ginger-adder todo → doing
- 2026-11-28T23:30:50Z tidy-ginger-adder: wrote the plan
- 2026-11-28T23:31:47Z tidy-ginger-adder: changed notes
- 2026-11-28T23:34:17Z tidy-ginger-adder: changed notes
- 2026-11-28T23:36:11Z tidy-ginger-adder: changed summary
- 2026-11-28T23:38:03Z tidy-ginger-adder doing → review
- 2026-11-28T23:43:36Z friendly-ebony-ibis: changed notes; ticked acceptance criteria
- 2026-11-28T23:43:36Z friendly-ebony-ibis review → done
