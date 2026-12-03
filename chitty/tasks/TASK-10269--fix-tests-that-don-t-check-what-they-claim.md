---
title: Fix tests that don't check what they claim
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

A test audit (2026-12-03) found tests that pass whether or not the behaviour they name works. Make each one able to fail, and show it fails against broken code before keeping it.

- `tests/test_next.py::test_run_inherits_stdin`: a stdin failure and the expected stall both print `TASK-1 left at todo`. Have the fake agent write what it read from stdin to a marker file and assert on that.
- `tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review`: the first half has the same weakness for the agent's working directory. Record `cwd` in a marker file.
- `tests/test_next.py::test_no_main_keeps_dependency_behavior_and_human_context_works`: the test environment sets `init.defaultBranch=main`, so there is always a `main` and the human half cannot fail. Use `git init -b trunk` and check the result directly, or delete the test if another test already covers it.
- `tests/test_cli.py::test_edit_replaces_notes_and_records_history` and `::test_set_notes_rejects_append_and_review_without_writing`: they add notes to TASK-2 but edit TASK-1, so replacing existing notes is never tested. Edit TASK-2.
- `tests/test_list_glyphs.py::test_label_summary` and `tests/test_release_version.py::test_ticket_selectors_match_labels_status_and_archive_parts`: the expected value is computed with the same logic as the code under test, so a wrong rule still passes. Use explicit input and expected-output examples.

## History

- 2026-12-03T10:37:30Z zesty-jade-newt → to-plan
- 2026-12-03T22:55:28Z plan-loop: changed owner
- 2026-12-03T22:55:28Z plan-loop to-plan → planning
