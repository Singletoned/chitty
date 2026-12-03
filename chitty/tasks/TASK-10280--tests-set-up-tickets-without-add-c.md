---
title: "Tests: set up tickets without `add -c`"
status: todo
labels:
  - epic:TASK-262
depends_on:
  - TASK-10279
created: 2026-12-03
moved_from: TASK-TFAF2J
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10182`, which removes `chitty add -c`. Many tests use `add -c` only to set up a ticket. Change those tests to write the ticket file directly, so that `TASK-10182` changes little more than the option. Only `tests/` changes.
- Use `ticket_file` in `tests/support.py`. It already writes a minimal `todo` ticket titled `example`; add keyword arguments for title, status, owner, labels and other frontmatter only as the tests below need them. It does not commit: `test_archive_done_tasks_makes_one_commit` commits the file itself with `git` before its first `chitty` command after writing it.
- Write to `chitty/human/` where the assertions depend on the context or a `HUMAN-` ID; use `chitty add --owner human` only where they do not. Where it passes `-c tasks`, drop the option.
- Tests to change (each passes `-c` or MCP `context` to `add`):
  - `tests/test_cli.py`: `edit_path` (a fixture used by about 26 tests: replace only its `Blocker` ticket, and keep its `add`), `test_add_and_show`, `test_dynamic_completion_lists_contexts_and_active_ids_first`, `test_list_defaults_to_active_tasks_in_all_contexts`, `test_list_preserves_context_and_numeric_order_for_priority_ties`, `test_context_review_override_can_disable_the_repository_default`, `test_context_review_override_can_require_review`, `test_archive_all_done_tasks`, `test_move_reports_the_moved_task_not_the_last_one_rewritten` and `test_init_preserves_custom_context_prefixes`. The two review tests write a `HUMAN-` file and make the same check with `chitty edit -s done`; the `init` test checks that `[contexts.human]` still has `prefix = "HUMAN"` in the config, which is weaker than adding a ticket but enough for what it is about.
  - `tests/test_next.py`: when the `add` helper is given `context`, it writes `<PREFIX>-1` with `ticket_file` in `chitty/<context>/`, using that context's prefix from the test's config, with the helper's other fields, and returns the ID.
  - `tests/test_list_needs_human.py`: `test_lists_exactly_tickets_needing_a_person` and the `add` call in `test_other_filters_apply`.
  - `tests/test_mcp.py`: `test_archives_every_done_task_without_an_id`.
  - `tests/test_autocommit.py`: `test_archive_done_tasks_makes_one_commit`.
  - `tests/test_property_hidden_entries.py`, `tests/test_statuses_planning.py`, and `test_show_edit_and_dependency_accept_suffix` in `tests/test_alphanumeric_ids.py`.
- Out of scope: tests about `add -c` or random IDs, which `TASK-10182` changes: `tests/test_backlog_context.py`, `tests/test_status_dropped.py`, `test_random_context_stays_numeric_off_main` in `tests/test_provisional_ids.py`, `test_order_check_and_add_ignore_alphanumeric_for_allocation` in `tests/test_alphanumeric_ids.py`, and `test_add_errors` and `test_contexts_file_warns_and_cannot_target_another_repo` in `tests/test_cli.py`. Also direct `Repo.add(context=...)` calls in `tests/test_store.py` and `tests/test_check.py`, and any `src/` change.
- No property test: it only changes how existing tests set up data. The existing property tests it touches keep their properties.

## Acceptance Criteria

- [ ] With a temporary, uncommitted edit that removes `@context_option` from `add` in `src/chitty/cli.py` (passing `None` to `resolve_add_target`) and the `context` parameter from the MCP `add` tool, `make test` fails only in the tests named as out of scope. Before the test changes, the same edit also fails the tests named above. Run it before and after, record both lists of failing tests in a note, then revert the edit.
- [ ] Regression tests: `make test` passes on the committed branch, and `git diff --stat main...HEAD -- src` is empty.

## History

- 2026-12-03T13:00:07Z plan-loop → planning
- 2026-12-03T13:00:22Z plan-loop planning → cold-read
- 2026-12-03T13:02:09Z plan-loop: changed dependencies, description
- 2026-12-03T13:02:09Z plan-loop cold-read → planning
- 2026-12-03T13:02:18Z plan-loop planning → cold-read
- 2026-12-03T13:03:49Z plan-loop: changed description, acceptance criteria
- 2026-12-03T13:03:49Z plan-loop cold-read → planning
- 2026-12-03T13:04:10Z plan-loop: changed owner
- 2026-12-03T13:04:10Z plan-loop planning → to-approve
- 2026-12-03T13:04:15Z plan-loop: renumbered from TASK-TFAF2J
- 2026-12-03T15:30:05Z human: changed owner
- 2026-12-03T15:30:05Z human to-approve → todo
