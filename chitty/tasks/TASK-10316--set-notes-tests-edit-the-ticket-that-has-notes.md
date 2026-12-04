---
title: "`--set-notes` tests: edit the ticket that has notes"
status: todo
created: 2026-12-03
moved_from: TASK-QZV9EJ
---

## Description

Two tests add notes to `TASK-2`, but edit and show `TASK-1` (made by the `edit_path` fixture, with no notes). So they never replace, or protect, existing notes.

In `tests/test_cli.py::test_edit_replaces_notes_and_records_history` and `tests/test_cli.py::test_set_notes_rejects_append_and_review_without_writing`, use `"2"` in every `edit` and `show`. Both pass this way on current source (checked).

Change only these two tests. Fixed examples, not properties: this corrects the ID in existing example tests.

## Acceptance Criteria

- [ ] `tests/test_cli.py::test_edit_replaces_notes_and_records_history` passes on unchanged source and fails when the `set_notes` branch of `Edit` in `src/chitty/store.py` (the `with_section("Notes", …)` call) temporarily keeps the existing notes before the new text
- [ ] Regression tests: `tests/test_cli.py::test_set_notes_rejects_append_and_review_without_writing` passes with every `edit` and `show` in it using `"2"`

## History

- 2026-12-03T23:15:30Z plan-loop → planning
- 2026-12-03T23:16:54Z plan-loop planning → cold-read
- 2026-12-03T23:18:03Z plan-loop: changed acceptance criteria
- 2026-12-03T23:18:03Z plan-loop cold-read → planning
- 2026-12-03T23:18:17Z plan-loop planning → to-approve
- 2026-12-03T23:18:25Z plan-loop: renumbered from TASK-QZV9EJ
- 2026-12-04T09:08:59Z human: changed owner
- 2026-12-04T09:08:59Z human to-approve → todo
