---
title: Let chitty inbox list any project's inbox
status: done
created: 2026-11-12
---

## Description

`chitty inbox` always opens the current repository (`_repo()`), so you cannot inspect another project's inbox or check a `--create` inbox from outside a Chitty repository. Add an optional `PROJECT` argument to `chitty inbox` (and optional `project` to the MCP `inbox` tool) for listing any registered project or repository path.

### Scope

In `src/chitty/inbox.py`:

- Extract `resolve_project(project: str) -> str` from `withdraw` (and have `withdraw` call it): return `project` if it is in `registered_projects()`; else if `_is_project_path(project)`, load its repo config, require `config.project`, call `check_project_owner(config.project, target)`, and return `config.project`; else raise `ChittyError(f"unknown project {project!r}; known projects: {known}")` (never creating an inbox directory).
- Update `list_waiting(target: Repo | str)` and `list_observations(target: Repo | str)` so a `Repo` uses `_project(target)` as today and a `str` uses `resolve_project(target)`.

In `src/chitty/cli.py`:

- Add optional `@click.argument("project", required=False, shell_complete=_complete_project)` to `inbox`.
- Refuse `--pull` combined with `PROJECT` via `click.UsageError("--pull cannot be combined with PROJECT")`.
- When `project is not None`, skip `_repo()`, list via `list_observations(project)` or `list_waiting(project)`, and omit the `chitty inbox --pull` hint on stderr.

In `src/chitty/mcp.py`:

- Add `project: str | None = None` to `inbox`: refuse `pull=True` with `project is not None` (`ChittyError`), and when `project is not None` return `list_waiting(project)` without calling `_repo()`.

Tests in `tests/test_property_inbox.py`, `tests/test_inbox.py`, and `tests/test_mcp.py`.

### Out of scope

- Pulling suggestions into another project (`--pull PROJECT` stays refused).
- Listing all projects' inboxes at once, or changing `chitty suggest` / `chitty inbox` output format when `PROJECT` is omitted.

## Acceptance Criteria

- [x] `tests.test_property_inbox.TestInboxProperties.test_resolve_and_list_project_names` uses Hypothesis over generated safe bare project names to verify that `resolve_project` and `list_waiting` return the waiting suggestions for registered names and raise `ChittyError` listing known projects without creating inbox directories for unregistered bare names.
- [x] `tests.test_inbox.TestInbox.test_inbox_lists_named_project_and_path_outside_repo` runs `chitty inbox` from a non-Chitty directory against a `--create` project (plain, `--json`, and `--observations`) and a Chitty repository path, verifying waiting items are listed without the `--pull` hint, unknown bare names exit 1 with known projects listed, and `--pull PROJECT` exits 2.
- [x] `tests.test_mcp.TestMcp.test_inbox_lists_named_project_and_refuses_pull_with_project` verifies the MCP `inbox` tool lists a `--create` project's suggestions when `project` is passed (including from a non-Chitty directory) and raises `ToolError` when both `pull=True` and `project` are given. Regression tests: `make check` passes.

## Plan

Extract shared project resolution, extend CLI and MCP listing without repository lookup, and add property and integration coverage. Verify new tests fail before implementation, then format and run make check.

## Notes

Before implementation, all three new focused tests failed: project resolution was missing, the CLI rejected PROJECT, and MCP attempted repository discovery. The property test also exposed a test cleanup issue, corrected before the passing run.

Reviewed: Complete diff inspected; focused tests independently verified against the merge base with the branch test patch.
1: pass - `make check` passes; merge-base pytest for `test_resolve_and_list_project_names` fails with missing `resolve_project`.
2: pass - `make check` passes; merge-base pytest for `test_inbox_lists_named_project_and_path_outside_repo` fails with unexpected argument `external`.
3: pass - `make check` passes (1461 passed); merge-base pytest for `test_inbox_lists_named_project_and_refuses_pull_with_project` fails with no Chitty configuration outside the repository.

## Summary

Added project-specific inbox listing to CLI and MCP with shared non-mutating project resolution. Focused tests failed before the change and pass afterward; make check passes.

## History

- 2026-11-12T21:43:29Z kind-yellow-vole → backlog
- 2026-11-12T21:43:30Z kind-yellow-vole: changed notes
- 2026-11-29T10:40:07Z zesty-teal-gannet backlog → planning
- 2026-11-29T10:41:16Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T10:41:16Z zesty-teal-gannet planning → cold-read
- 2026-11-29T10:41:39Z zesty-teal-gannet: changed description
- 2026-11-29T10:43:49Z zesty-teal-gannet cold-read → planning
- 2026-11-29T10:44:15Z zesty-teal-gannet planning → todo
- 2026-11-29T10:46:10Z intrepid-hazel-wren todo → doing
- 2026-11-29T10:48:27Z intrepid-hazel-wren: wrote the plan
- 2026-11-29T10:49:34Z intrepid-hazel-wren: changed notes
- 2026-11-29T10:51:49Z intrepid-hazel-wren: changed summary
- 2026-11-29T10:53:47Z intrepid-hazel-wren doing → review
- 2026-11-29T11:04:50Z youthful-teal-yellowhammer: changed notes; ticked acceptance criteria
- 2026-11-29T11:04:50Z youthful-teal-yellowhammer review → done
