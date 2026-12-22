---
title: Replace the `Context` class with one ticket folder
status: done
depends_on:
  - TASK-10597
  - TASK-10573
created: 2026-12-21
moved_from: TASK-ZDD6QJ
---

## Description

Contexts were removed by "Remove contexts (parent)" (`TASK-262`), but the code still has a `Context` class and `Repo` methods that return lists of them. After "Read tickets only from `chitty/tasks/`" (`TASK-10597`) a repository has exactly one ticket folder, so every such list holds one item and every loop over it is pointless. A reader will assume the removed feature still exists.

Replace the class and the lists with one folder:

- `Context` in `src/chitty/store.py` becomes `TicketFolder`. It keeps `prefix`, `old_prefixes`, `prefixes`, `directory` and `archive_directory`, and loses `name`.
- `Repo.ticket_folder` returns the only one. `Repo.contexts()`, `context()`, `default_context` and `context_of()` go.
- Functions that take a context, or a list of them, such as `Repo.tasks`, `Repo.add`, `Repo.next_number` and `check`, lose that parameter and use `Repo.ticket_folder`. Loops over contexts go too.
- `StoredTask.context` and `TicketFacts.context` go, because they are always `tasks`.
- Local names, comments and docstrings that mean a ticket folder say so.

Behaviour does not change. JSON output keeps its `"context": "tasks"` field, because scripts may read it. If removing `context_of()` leaves an error that can no longer happen, delete that error.

Tests that call the old methods move to the new ones. Delete a test only if it checks something that no longer exists, such as `tests/test_property_selection_context.py`.

This also waits for "Remove "context" from help, messages and docs" (`TASK-10573`), which edits the same lines.

Out of scope:

- `RepoConfig.contexts` and `default_context` in `src/chitty/config.py` (a later ticket).
- Code that reads or removes old `[contexts.*]` settings, such as `_remove_context_settings`.
- `CONTEXT_NAME_RE` and `RESERVED_CONTEXT_NAMES`, which recognise old folders.
- Other meanings of the word, such as `click.Context`, the MCP `Context` and the error report's `context` in `src/chitty/run.py`.

No property test: this removes code that existing tests cover.

## Acceptance Criteria

- [ ] `git grep -nP '^class Context\b|\bcontext_of\b|(repo|store)\.(default_)?contexts?\b' -- src tests` finds nothing, and neither `StoredTask` nor `TicketFacts` has a `context` field.
- [ ] Regression tests: `tests/test_ticket_folder.py::test_json_keeps_context_field` checks that `chitty show <ID> --json` still gives `"context": "tasks"` for an active and an archived ticket, and that `chitty list --json` gives it for the active one. `make check test` passes.

## Plan

Replace the single-context store API with a ticket folder, update callers and tests while preserving JSON compatibility, then run formatting, checks and the full test suite.

## Notes

### 2026-12-22T19:11:31Z zesty-indigo-dormouse

Added and committed the JSON compatibility regression test (28217caf1); it passes on the existing implementation, as expected for a regression test. make check passes. The Context replacement and caller/test updates remain to be implemented; ticket remains doing.

### 2026-12-22T19:22:32Z zesty-indigo-dormouse

Full make test after the refactor: 2367 passed, 791 subtests passed, 4 failed. Three assertions expected the removed unknown-prefix error; the planning page fixture still mocked the old two-argument tasks method and caused repeated HTTP handler TypeErrors. Updating those fixtures and assertions for the requested API.

### 2026-12-22T19:44:07Z brisk-jade-quail

Reviewed: The single-folder refactor and JSON compatibility are sound.
1: pass - The specified git grep returned no matches; inspected StoredTask and TicketFacts definitions, neither has a context field.
2: pass - tests/test_ticket_folder.py covers active and archived show and active list JSON; make check test passed (2371 tests, 791 subtests, 94.42% coverage).

## Summary

Replaced the single-context store API with TicketFolder and updated callers, checks, imports and tests. Removed context from stored and selection facts while preserving JSON compatibility. make check test passed: 2371 tests, 791 subtests, 94.42% coverage; the requested grep found no matches.

## History

- 2026-12-21T19:41:11Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-ZDD6QJ
- 2026-12-21T22:51:24Z plan-loop to-plan → planning
- 2026-12-21T22:53:01Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-21T22:53:09Z plan-loop planning → cold-read
- 2026-12-21T22:53:40Z plan-loop: cold read
- 2026-12-21T22:53:42Z plan-loop cold-read → planning
- 2026-12-21T22:53:50Z plan-loop: changed acceptance criteria
- 2026-12-21T22:53:55Z plan-loop planning → cold-read
- 2026-12-21T22:54:29Z plan-loop: cold read
- 2026-12-21T22:54:31Z plan-loop cold-read → planning
- 2026-12-21T22:54:45Z plan-loop planning → to-approve
- 2026-12-21T23:27:30Z human to-approve → todo
- 2026-12-22T19:06:40Z zesty-indigo-dormouse todo → doing
- 2026-12-22T19:10:08Z zesty-indigo-dormouse: ran work with agent_command
- 2026-12-22T19:10:26Z zesty-indigo-dormouse: wrote the plan
- 2026-12-22T19:11:31Z zesty-indigo-dormouse: changed notes
- 2026-12-22T19:22:32Z zesty-indigo-dormouse: changed notes
- 2026-12-22T19:27:14Z zesty-indigo-dormouse: changed summary
- 2026-12-22T19:30:43Z zesty-indigo-dormouse: changed owner
- 2026-12-22T19:30:43Z zesty-indigo-dormouse doing → review
- 2026-12-22T19:37:00Z brisk-jade-quail: ran review with agent_command
- 2026-12-22T19:44:07Z brisk-jade-quail: changed notes
- 2026-12-22T19:44:07Z brisk-jade-quail review → done
