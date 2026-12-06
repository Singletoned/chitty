---
title: Remove the `parent` field from ticket files
status: done
labels:
  - needs-minor
depends_on:
  - TASK-10086
created: 2026-11-27
moved_from: TASK-A2GEFR
---

## Description

Last of three (after `TASK-10085`, which migrates every `parent:` to an `epic:<ID>` label on setup upgrade, and `TASK-10086`, which removes the options): remove `parent` from the ticket model and everything that reads it.

- `src/chitty/model.py`: remove `parent` from `Frontmatter` and `FIELD_ORDER`. A file that still has it is refused, through the existing `extra_forbidden` handling, with ``parent was replaced by epic:<ID> labels; run `chitty init` in the main checkout to migrate``.
- `src/chitty/check.py`: the parent graph and cycle check, and `fix`'s parent-ID repair.
- `src/chitty/store.py` and `src/chitty/renumbering.py`: `move` and renumbering stop rewriting `parent`.
- `src/chitty/import_backlog.py`: a Backlog.md parent becomes an `epic:<ID>` label on the child instead of `parent`, and its parent checks go.
- Docs: the `parent` row in `docs/plan/task-file.md`, and `parent` in `docs/plan/ids.md` and the remaining `docs/plan/cli.md` lines.

`parent_to_label` and its use in `init_repo` stay: repositories upgrading from older versions still need them, and they do not use the model to read `parent`.

Tests that use `parent` (for example `tests/test_next.py`, `tests/test_property_renumbering.py`, `tests/test_provisional_link_guard.py`, `tests/ticket_placements.py`) are deleted or rewritten. No property: code removal, covered by the existing tests and `TASK-10085`'s property.

Out of scope: rewriting `epic:` labels when tickets are renumbered or moved.

## Acceptance Criteria

- [x] A ticket file with a `parent` key fails to parse with the message below, shown by a test in `tests/test_init_workflow.py` that fails before the change; the same test shows `init_repo` still migrates such a file (record both runs in a note)
- [x] Imported Backlog.md subtasks keep their labels and gain `epic:<parent ID>`, shown by a test beside the existing Backlog.md import tests that fails before the change
- [x] Regression tests: the `parent_to_label` property test and the remaining tests pass after removing or rewriting those that used `parent`; the `move` help in `src/chitty/cli.py` no longer mentions `parent`; `make check` passes

## Plan

Add failing migration and import tests, then remove legacy model and reference handling while retaining setup migration. Rewrite affected tests and documentation, format, and run the full check.

## Notes

Before implementation, the focused migration test failed because parsing accepted parent; the focused import test failed because the epic label was missing.

After implementation, the focused migration and import tests both pass. The migration assertion uses ChittyError, the actual parse exception type.

Decided: imported subtasks whose parent is absent or deleted retain their epic label, because labels are not validated references and the ticket removes parent checks.

Reviewed: complete diff inspected; focused tests verified against merge base and branch.
1: pass - merge-base pytest test_legacy_parent_is_rejected_then_migrated failed with ChittyError not raised; make check passes it on branch, including init_repo migration.
2: pass - merge-base pytest test_subtask_keeps_labels_and_gains_epic failed with missing epic:WORK-7; make check passes it on branch.
3: pass - make check: 1397 passed, 749 subtests passed; parent_to_label property included; move help no longer mentions parent.

## Summary

Removed legacy parent fields and reference handling, retained setup migration, and imported subtasks as epic labels. Updated tests and documentation; make check passed (1397 tests).

## History

- 2026-11-27T11:30:34Z mellow-umber-urchin → planning
- 2026-11-27T11:31:09Z mellow-umber-urchin planning → cold-read
- 2026-11-27T11:33:00Z mellow-umber-urchin: changed acceptance criteria
- 2026-11-27T11:33:00Z mellow-umber-urchin cold-read → planning
- 2026-11-27T11:33:10Z mellow-umber-urchin planning → todo
- 2026-11-27T11:33:32Z mellow-umber-urchin: renumbered from TASK-A2GEFR
- 2026-11-28T09:57:05Z nimble-pearl-otter todo → doing
- 2026-11-28T09:59:07Z nimble-pearl-otter: wrote the plan
- 2026-11-28T09:59:33Z nimble-pearl-otter: changed notes
- 2026-11-28T10:00:28Z nimble-pearl-otter: changed notes
- 2026-11-28T10:18:42Z nimble-pearl-otter: changed notes
- 2026-11-28T10:18:49Z nimble-pearl-otter: changed summary; ticked acceptance criteria
- 2026-11-28T10:20:29Z nimble-pearl-otter doing → review
- 2026-11-28T10:25:28Z youthful-lilac-otter: changed notes
- 2026-11-28T10:25:28Z youthful-lilac-otter review → done
- 2026-12-06T13:26:38Z plan-loop: changed description
