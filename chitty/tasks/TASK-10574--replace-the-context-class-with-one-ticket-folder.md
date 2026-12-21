---
title: Replace the `Context` class with one ticket folder
status: todo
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
