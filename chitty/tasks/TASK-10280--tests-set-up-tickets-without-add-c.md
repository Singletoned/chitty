---
title: "Tests: set up tickets without `add -c`"
status: done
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

## Plan

Temporarily remove the CLI and MCP context inputs and record the baseline failures. Restore production code, replace only the specified test setup with ticket_file or context-free adds, then repeat the temporary removal and record failures. Restore production code, format, run checks and tests, commit, and hand off for review.

## Notes

### 2026-12-03T15:44:42Z witty-teal-adder

Temporary removal of CLI and MCP add context: before, make test failed or errored in:

FAILED tests/test_backlog_context.py::test_move_to_tasks_promotes_backlog_and_rewrites_references
FAILED tests/test_alphanumeric_ids.py::test_show_edit_and_dependency_accept_suffix
FAILED tests/test_alphanumeric_ids.py::test_order_check_and_add_ignore_alphanumeric_for_allocation
FAILED tests/test_cli.py::test_init_preserves_custom_context_prefixes
FAILED tests/test_cli.py::test_archive_all_done_tasks
FAILED tests/test_cli.py::test_contexts_file_warns_and_cannot_target_another_repo
FAILED tests/test_cli.py::test_add_and_show
FAILED tests/test_cli.py::test_move_reports_the_moved_task_not_the_last_one_rewritten
FAILED tests/test_cli.py::test_add_errors
FAILED tests/test_cli.py::test_dynamic_completion_lists_contexts_and_active_ids_first
FAILED tests/test_cli.py::test_list_defaults_to_active_tasks_in_all_contexts
FAILED tests/test_cli.py::test_context_review_override_can_disable_the_repository_default
FAILED tests/test_cli.py::test_context_review_override_can_require_review
FAILED tests/test_cli.py::test_list_preserves_context_and_numeric_order_for_priority_ties
FAILED tests/test_next.py::test_tie_breaks_across_contexts_by_task_id
FAILED tests/test_next.py::test_selection_excludes_each_ineligible_ticket
FAILED tests/test_mcp.py::test_archives_every_done_task_without_an_id
FAILED tests/test_autocommit.py::test_archive_done_tasks_makes_one_commit
FAILED tests/test_next.py::test_no_main_keeps_dependency_behavior_and_human_context_works
FAILED tests/test_list_needs_human.py::test_lists_exactly_tickets_needing_a_person
FAILED tests/test_next.py::test_explicit_ticket_action_validates_status_and_dependencies
FAILED tests/test_list_needs_human.py::test_other_filters_apply
FAILED tests/test_backlog_context.py::test_add_gives_a_random_number
FAILED tests/test_backlog_context.py::test_plain_add_in_a_linked_worktree_uses_default_context
FAILED tests/test_backlog_context.py::test_retries_a_number_already_used
FAILED tests/test_backlog_context.py::test_retries_a_number_used_only_on_another_branch
FAILED tests/test_backlog_context.py::test_raises_when_no_number_is_free
FAILED tests/test_backlog_context.py::test_todo_add_is_backlog_and_edit_cannot_promote_it
FAILED tests/test_provisional_ids.py::test_random_context_stays_numeric_off_main
FAILED tests/test_property_hidden_entries.py::test_hidden_entries
FAILED tests/test_statuses_planning.py::test_list_without_status_shows_planning_and_cold_read
FAILED tests/test_status_dropped.py::test_backlog_ticket_cannot_be_dropped
FAILED tests/test_status_dropped.py::test_add_dropped_is_refused
ERROR tests/test_cli.py::test_edit_everything
ERROR tests/test_cli.py::test_edit_appends_repeated_notes_in_order
ERROR tests/test_cli.py::test_edit_rm_note_replaces_one_note
ERROR tests/test_cli.py::test_edit_replaces_notes_and_records_history
ERROR tests/test_cli.py::test_set_notes_rejects_append_and_review_without_writing
ERROR tests/test_cli.py::test_edit_sets_criterion_in_place_and_unticks_it
ERROR tests/test_cli.py::test_edit_set_criterion_rejects_invalid_and_conflicting_numbers
ERROR tests/test_cli.py::test_edit_set_criterion_is_rejected_in_review
ERROR tests/test_cli.py::test_edit_rejects_adding_criterion_in_review
ERROR tests/test_cli.py::test_edit_rejects_removing_criterion_in_review
ERROR tests/test_cli.py::test_edit_rejects_removing_criterion_when_completing_review
ERROR tests/test_cli.py::test_edit_can_add_criterion_when_entering_review
ERROR tests/test_cli.py::test_edit_note_file_reads_backticks_from_stdin
ERROR tests/test_cli.py::test_edit_note_file_follows_inline_notes
ERROR tests/test_cli.py::test_note_appends_a_note
ERROR tests/test_cli.py::test_unchanged_edit_does_not_write
ERROR tests/test_cli.py::test_files
ERROR tests/test_cli.py::test_errors
ERROR tests/test_cli.py::test_note_requires_exactly_one_text_source
ERROR tests/test_cli.py::test_planning_claim_refuses_other_actor_writes_until_released
ERROR tests/test_cli.py::test_description_headings_cannot_create_sections
ERROR tests/test_cli.py::test_replace_in_description_requires_exactly_one_nonempty_match
ERROR tests/test_cli.py::test_replace_in_description_matches_wrapped
ERROR tests/test_cli.py::test_replace_in_description_refuses_wrapped_ambiguity
ERROR tests/test_cli.py::test_replace_in_description_applies_pairs_in_order
ERROR tests/test_cli.py::test_replace_in_description_checks_each_result_before_writing

After, make test failed only in out-of-scope tests:

FAILED tests/test_backlog_context.py::test_move_to_tasks_promotes_backlog_and_rewrites_references
FAILED tests/test_alphanumeric_ids.py::test_order_check_and_add_ignore_alphanumeric_for_allocation
FAILED tests/test_cli.py::test_contexts_file_warns_and_cannot_target_another_repo
FAILED tests/test_cli.py::test_add_errors
FAILED tests/test_backlog_context.py::test_add_gives_a_random_number
FAILED tests/test_backlog_context.py::test_plain_add_in_a_linked_worktree_uses_default_context
FAILED tests/test_backlog_context.py::test_retries_a_number_already_used
FAILED tests/test_backlog_context.py::test_retries_a_number_used_only_on_another_branch
FAILED tests/test_backlog_context.py::test_raises_when_no_number_is_free
FAILED tests/test_backlog_context.py::test_todo_add_is_backlog_and_edit_cannot_promote_it
FAILED tests/test_provisional_ids.py::test_random_context_stays_numeric_off_main
FAILED tests/test_status_dropped.py::test_add_dropped_is_refused
FAILED tests/test_status_dropped.py::test_backlog_ticket_cannot_be_dropped

Restored both source files after the experiment.

### 2026-12-03T15:57:03Z able-amber-falcon

Reviewed: Context-free test setup is ready.
1: pass - Independently removed CLI and MCP add context in a temporary merge-base worktree and ran make test before and after applying the test diff. Before, the in-scope tests failed or errored; after, only the 13 out-of-scope tests listed in the worker's note failed. The worktree was removed.
2: pass - make test on the committed branch: 1524 passed, 772 subtests passed. git diff --stat main...HEAD -- src produced no output.

## Summary

Replaced in-scope context-dependent add setup with direct ticket fixtures or default-context adds. Temporary CLI and MCP context removal now fails only the out-of-scope tests; both failure lists are in the note. make check and make test pass; no src changes.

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
- 2026-12-03T15:35:42Z witty-teal-adder todo → doing
- 2026-12-03T15:37:40Z witty-teal-adder: wrote the plan
- 2026-12-03T15:44:42Z witty-teal-adder: changed notes
- 2026-12-03T15:46:36Z witty-teal-adder: changed summary
- 2026-12-03T15:48:24Z witty-teal-adder doing → review
- 2026-12-03T15:57:03Z able-amber-falcon: changed notes
- 2026-12-03T15:57:03Z able-amber-falcon review → done
