---
title: Turn each `parent:` into an `epic:<ID>` label on setup upgrade
status: done
labels:
  - needs-minor
created: 2026-11-27
moved_from: TASK-K2KFGM
---

## Description

Decided with the person, 2026-11-27: `parent` only ever grouped tickets (TASK-376 has 53 children and an empty description), which a label does as well. Grouping moves to `epic:<name>` labels and the `parent` field goes, in three tickets: this migration, then removing the options (`TASK-10086`), then the field (`TASK-10084`). Ticket files forbid unknown keys, so every `parent:` line must be gone before the field is removed, in every repository using Chitty.

Pure function, in `src/chitty/store.py` beside `init_repo`: `parent_to_label(text: str) -> str` takes a ticket file's text. With no `parent` key in its frontmatter it returns the text unchanged. Otherwise it loads the frontmatter as YAML, removes `parent`, adds `epic:<value>` to the end of `labels` (created if absent, not added twice), validates the result with `Frontmatter`, and renders the frontmatter as Chitty writes it; the body after the closing `---` is unchanged. It must not need `Frontmatter` to accept `parent`, so it keeps working once `TASK-10084` removes the field.

In `init_repo`, in the existing-config branch, before the `planning` migration (the first place that parses tickets with the model): apply `parent_to_label` to every ticket, active and archived, in each configured context, adding changed files to `written` and their first state to `originals`. The `planning` migration must then keep that first snapshot (`setdefault`, not `=`), so a failed upgrade restores the original bytes. Not gated on `recorded_version`: it changes nothing once no `parent` is left.

`init_repo` runs on `chitty init`, and automatically on the first write with `autocommit` (`Repo._check_setup_version`). A repository that only reads until after `TASK-10084` gets that ticket's parse error, which says to run `chitty init`.

Tests, in `tests/test_init_workflow.py`:

- Property, with Hypothesis, over ticket texts from `tests/ticket_strategies.py`, with or without a `parent` line and with zero or more labels (one possibly already `epic:<value>`): the result parses; it has no `parent`; its labels are the old labels plus `epic:<value>` exactly once; the body is unchanged; applying it twice equals once; and with no `parent` the text is unchanged.
- `init_repo(root, False, "chitty: upgrade repository setup")` at the real `CHITTY_VERSION` (as the `planning` cases do), with an active and an archived ticket each with `parent: TASK-1`, and one without: the two parse with labels `["epic:TASK-1"]` and no `parent`, the third is byte-identical, and both paths are in the returned list.

Out of scope: the holder tickets themselves (they become ordinary tickets); `parent` references on unlanded branches; renaming labels.

## Acceptance Criteria

- [x] The property test for `parent_to_label` and the `init_repo` test pass, and fail before the change (record both runs in a note)
- [x] Regression tests: `tests/test_init_workflow.py` passes, including the `planning` migration cases; `make check` passes

## Plan

Add a failing regression for delimiter-like scalar text, then split frontmatter on whole delimiter lines and run the workflow tests and full checks.

## Notes

Before implementation: the property test failed because parent_to_label did not exist; the current-version init test failed because parent remained TASK-1. Both were run together with pytest.

After implementation: pytest tests/test_init_workflow.py passed (14 tests), including the property, current-version active/archive migration, planning regressions and rollback; make check passed (1395 tests).

Review failed (tests): A valid frontmatter scalar ending in three hyphens defeats the migration; cover delimiter-like text in a test and split only on whole delimiter lines.
1: fail - The two added tests pass on the branch; at the merge base with the test diff applied, `python -m pytest -q tests/test_init_workflow.py::TestParentMigration::test_parent_to_label_property tests/test_init_workflow.py::TestSharedPlanningUpgrade::test_current_version_migrates_parents_in_active_and_archive` failed with missing `parent_to_label` and `AssertionError: 'TASK-1' is not None`. However, running `parse` and `parent_to_label` on a valid ticket with `title: hello---`, `parent: TASK-1`, and the usual delimiters printed `before: TASK-1` and `after: TASK-1`: the substring split mistakes the title suffix for the closing delimiter and silently leaves the parent, so upgrade will not remove every parent. Extend the property or add a case for valid delimiter-like scalar text and fix the split.
2: pass - `.venv/bin/python -m pytest -q tests/test_init_workflow.py` passed 14 tests; `make check` passed 1395 tests and 747 subtests.

Delimiter-suffix regression failed before the fix: the migrated ticket still had parent TASK-2.

Delimiter-suffix regression now passes; tests/test_init_workflow.py passed 15 tests and make check passed 1396 tests.

Reviewed: The delimiter-suffix issue in the earlier review is fixed and covered.
1: pass - Both tests pass in `.venv/bin/python -m pytest -q tests/test_init_workflow.py`; applying the test diff at merge base and running the two named tests with `PYTHONPATH` pointed at that checkout produced `AttributeError: module 'chitty.store' has no attribute 'parent_to_label'` and `AssertionError: 'TASK-1' is not None`, respectively.
2: pass - `.venv/bin/python -m pytest -q tests/test_init_workflow.py` passed 15 tests; `make check` passed 1396 tests and 747 subtests.

## Summary

Migrates legacy parent fields to epic labels on setup upgrade, including delimiter-like scalar text, and preserves rollback snapshots. Workflow tests and make check pass.

## History

- 2026-11-27T11:29:19Z mellow-umber-urchin → planning
- 2026-11-27T11:29:49Z mellow-umber-urchin: changed description
- 2026-11-27T11:30:56Z mellow-umber-urchin planning → cold-read
- 2026-11-27T11:32:56Z mellow-umber-urchin: changed description
- 2026-11-27T11:32:56Z mellow-umber-urchin cold-read → planning
- 2026-11-27T11:33:02Z mellow-umber-urchin planning → todo
- 2026-11-27T11:33:32Z mellow-umber-urchin: renumbered from TASK-K2KFGM
- 2026-11-28T01:26:09Z quick-lilac-stoat todo → doing
- 2026-11-28T01:28:07Z quick-lilac-stoat: wrote the plan
- 2026-11-28T01:28:37Z quick-lilac-stoat: changed notes
- 2026-11-28T01:31:18Z quick-lilac-stoat: changed notes
- 2026-11-28T01:31:25Z quick-lilac-stoat: changed summary
- 2026-11-28T01:33:06Z quick-lilac-stoat doing → review
- 2026-11-28T01:38:26Z youthful-amber-eel: changed acceptance criteria, notes
- 2026-11-28T01:38:26Z youthful-amber-eel review → doing
- 2026-11-28T01:41:20Z witty-teal-crane: wrote the plan
- 2026-11-28T01:41:37Z witty-teal-crane: changed notes
- 2026-11-28T01:43:34Z witty-teal-crane: changed notes, summary
- 2026-11-28T01:45:17Z witty-teal-crane doing → review
- 2026-11-28T01:50:23Z sunny-ginger-toad: changed notes; ticked acceptance criteria
- 2026-11-28T01:50:23Z sunny-ginger-toad review → done
