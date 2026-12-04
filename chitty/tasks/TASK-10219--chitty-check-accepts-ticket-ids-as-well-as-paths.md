---
title: '`chitty check` accepts ticket IDs as well as paths'
status: done
created: 2026-12-02
---

## Description

`chitty check TASK-592` treats the ID as a path and fails with `TASK-592: not a task file in any chitty context`. Other commands take IDs, so agents try this first and waste a call.

Make `chitty check` and the MCP `check` tool accept ticket IDs as well as paths, mixed in any order.

### Change

Add `check_paths(repo: Repo, arguments: Sequence[str]) -> list[Path]` to `src/chitty/check.py`. `check_` in `src/chitty/cli.py` and `check` in `src/chitty/mcp.py` both pass their arguments through it, then call `check_repo` as now. `check_repo` itself does not change. For each argument:

- If it contains `/`, or `repo.resolve` raises `ids.IdError`, it is a path: return `Path(argument)`, as now.
- Otherwise it is an ID, in any letter case; a bare number uses the default prefix. Return every file that `scan(..., allow_any_prefix=True)` finds for that ID, without a problem, in the `repo.discovered_contexts()`, active or archived. The file's ID comes from `ids.parse_filename`. If there is none, raise `ChittyError` with `no file for <ID> in this checkout`.

Returning every file means a shared ID is reported on each of its files. Skipping entries with a problem means a stray file does not block the check.

An ID can never be a ticket's filename, which ends in `.md`, so no valid path changes meaning. The check reads this checkout's copy, as it does for a path, even if another branch has a newer one. A file with broken contents is still found, because only its filename is read.

Do not reuse `Repo.renumber_target`: it refuses shared IDs and fails on stray files.

In `check_`, change the argument type from `click.Path(path_type=Path)` to strings, keep the parameter's plural and show `[ID|PATH]...` as its metavar. The MCP parameter stays `paths`. Update the `check_` help, the MCP tool description, the `check` line in `README.md` and `docs/plan/cli.md`.

Out of scope: `chitty fix`, shell completion, and checking copies on other branches.

## Acceptance Criteria

- [x] `tests/test_property_check_paths.py::test_id_matches_path` (Hypothesis): for tickets with numeric or alphanumeric suffixes, active or archived, in configured and unconfigured directories, and the ID in any letter case, `check_paths` given the ID returns that ticket's file and nothing else. A bare number does the same for the default prefix. Arguments may be any mix of IDs and paths; the result keeps their order.
- [x] `tests/test_cli.py::test_check_accepts_ids` (example test: fixed CLI cases) covers: an ID of a ticket with broken front matter reports that problem and exits 1; another, clean ticket's ID exits 0 with no output, despite the broken ticket and a stray file; a shared ID reports both files; an unknown ID exits 1 with `no file for TASK-99 in this checkout`.
- [x] `tests/test_mcp.py::test_check_accepts_ids` (example test: thin front end): for a ticket whose only problem is a warning, MCP `check` with `paths=["1"]` returns exactly one problem, with that ticket's path and severity `warning`, and equals `chitty check --json 1`.

## Plan

Resolve ID arguments centrally by scanning discovered contexts, preserving path and argument order; wire both front ends and update help. Add property and front-end tests, first demonstrating the bug, then run formatting and checks.

## Notes

### 2026-12-04T00:04:43Z quick-teal-zander

Before the fix, both new CLI and MCP tests failed: IDs were reported as paths outside any context.

### 2026-12-04T00:12:22Z calm-zinc-otter

Reviewed: Complete diff inspected; make check and all three targeted tests pass.
1: pass - test_id_matches_path passes; on the merge base with branch tests and PYTHONPATH pointing at its src, pytest fails collection because check_paths does not exist.
2: pass - test_check_accepts_ids passes; on the merge base pytest fails because task-1 is treated as a path outside any context.
3: pass - MCP test_check_accepts_ids passes; on the merge base pytest fails because 1 is treated as a path outside any context.

## Summary

CLI and MCP check expand IDs to matching checkout files, including shared and archived IDs; paths remain supported. Property and front-end tests pass, as do make check and make test.

## History

- 2026-12-02T15:48:19Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:19Z kind-ebony-gannet: changed notes
- 2026-12-03T19:42:56Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:15:17Z plan-loop: changed owner
- 2026-12-03T20:15:17Z plan-loop to-plan → planning
- 2026-12-03T20:16:15Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T20:16:15Z plan-loop planning → cold-read
- 2026-12-03T20:17:36Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:17:36Z plan-loop cold-read → planning
- 2026-12-03T20:17:43Z plan-loop planning → to-approve
- 2026-12-03T22:46:02Z human: changed owner
- 2026-12-03T22:46:02Z human to-approve → todo
- 2026-12-04T00:02:27Z quick-teal-zander todo → doing
- 2026-12-04T00:04:08Z quick-teal-zander: wrote the plan
- 2026-12-04T00:04:43Z quick-teal-zander: changed notes
- 2026-12-04T00:07:14Z quick-teal-zander: changed summary
- 2026-12-04T00:08:40Z quick-teal-zander doing → review
- 2026-12-04T00:12:22Z calm-zinc-otter: changed notes; ticked acceptance criteria
- 2026-12-04T00:12:22Z calm-zinc-otter review → done
