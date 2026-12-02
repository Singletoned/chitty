---
title: Edit and archive tickets in unconfigured directories under `chitty/`
status: done
labels:
  - epic:TASK-262
depends_on:
  - TASK-266
created: 2026-11-11
---

## Description

- Part of removing contexts (`TASK-262`). Since `TASK-266`, a ticket in a directory under `chitty/` with no `[contexts.*]` table (for example `chitty/other/OTHER-1--x.md`) can be read but not written: `_edit_stored` and `_set_archived` in `src/chitty/store.py` refuse with `cannot write ticket in unconfigured context`. `TASK-10185` will make `chitty/human/` and `chitty/backlog/` unconfigured, so their tickets need writes first.
- Make `chitty edit`, `chitty archive <ID>` and `chitty archive` with no ID work on them, in both `archive` modes. Such a ticket's context is the `Context` from `discovered_contexts()` (name = directory name, path `chitty/<name>/`, archive in its `archive/`). It has no `random_ids` and no per-context `review`, so `chitty.toml`'s top-level `review` decides whether `-s done` needs `-s review` first.
- Where to change: remove both refusals; use `self.config.contexts.get(...)` instead of indexing it in `review_required` and in the `random_ids` check in `_edit_stored`; in the `-s done` check in `_edit_stored`, pass `review_required` the context from `discovered_contexts()` instead of `self.context(stored.context)`, which raises for these names; in `_set_archived`, take the context from `discovered_contexts()` instead of `self.context(...)`; make `archive_done` loop over `discovered_contexts()` instead of `contexts()`.
- Out of scope: tickets in directories that exist only on a non-`main` branch (`_ref_files` skips unconfigured prefixes there); `referenced_tasks` still recognising only configured prefixes; adding, moving or renumbering tickets into these directories (`next_number`, `add`, `move`). No new tickets are ever created there.
- `tests/test_unconfigured_directories.py::TestUnconfiguredDirectories::test_dependency_check_next_and_write_error` asserts the old refusal; drop that part and keep its `check` and `next` assertions.
- No property test: a few fixed write commands on one kind of directory, each covered by a case below.

## Acceptance Criteria

- [x] New test `tests/test_unconfigured_directories.py::TestUnconfiguredDirectories::test_edit_and_done_follow_top_level_review`: with the test `CONFIG` (top-level `review` resolves to true; no `other` context), a `todo` ticket written at `chitty/other/OTHER-1--x.md` accepts `chitty edit OTHER-1 -s doing` and stays at that path with status `doing`; `chitty edit OTHER-1 -s done` is then refused with `setting status done requires -s review first`; after `-s review`, `-s done` succeeds. It fails today.
- [x] New test `tests/test_unconfigured_directories.py::TestUnconfiguredDirectories::test_archive_by_id_and_all_done`: a `done` ticket `chitty/other/OTHER-1--x.md` is moved to `chitty/other/archive/OTHER-1--x.md` by `chitty archive OTHER-1`; a second `done` ticket `chitty/other/OTHER-2--y.md` is moved to `chitty/other/archive/` by `chitty archive` with no ID. It fails today.
- [x] Regression tests: `tests/test_unconfigured_directories.py`, `tests/test_archive_referenced_tickets.py`.

## Plan

Add failing CLI tests for editing and archiving discovered directories, including both archive modes. Resolve discovered contexts for writes and fall back to top-level review and non-random IDs. Run regression tests, format and full checks.

## Notes

### 2026-12-02T00:56:51Z rosy-navy-stoat

Before the fix, all three new tests failed: editing and move-archiving were refused, and bulk delete left the unconfigured ticket in place.

### 2026-12-02T00:57:26Z rosy-navy-stoat

Decided: review to done in the acceptance test uses a Reviewed note and independence override, because existing workflow validation requires them.

### 2026-12-02T01:07:11Z open-silver-kestrel

Reviewed: implementation and complete diff checked; no defects found.
1: pass - test_edit_and_done_follow_top_level_review passes in make check; with branch test changes on the merge base and PYTHONPATH set to its src, pytest failed with "cannot write ticket in unconfigured context 'other'".
2: pass - test_archive_by_id_and_all_done passes in make check; the same merge-base pytest run failed with "cannot write ticket in unconfigured context 'other'". Delete-mode test also failed before the change and passes now.
3: pass - make check passed all 1548 tests, including both specified regression files, plus ruff and pyright.

## Summary

Enabled edits and archive-by-ID or bulk archive in discovered unconfigured directories, honoring top-level review and both archive modes. New tests failed before the fix; regression tests and make check pass.

## History

- 2026-11-11T13:42:18Z vivid-yellowhammer → backlog
- 2026-12-01T16:40:36Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:29:30Z plan-loop: changed owner
- 2026-12-01T22:29:30Z plan-loop to-plan → planning
- 2026-12-01T22:30:45Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:30:45Z plan-loop planning → cold-read
- 2026-12-01T22:31:39Z plan-loop: changed description
- 2026-12-01T22:31:39Z plan-loop cold-read → to-approve
- 2026-12-01T22:44:41Z human: changed owner
- 2026-12-01T22:44:41Z human to-approve → todo
- 2026-12-02T00:54:06Z rosy-navy-stoat todo → doing
- 2026-12-02T00:56:31Z rosy-navy-stoat: wrote the plan
- 2026-12-02T00:56:51Z rosy-navy-stoat: changed notes
- 2026-12-02T00:57:26Z rosy-navy-stoat: changed notes
- 2026-12-02T00:59:35Z rosy-navy-stoat: changed summary; ticked acceptance criteria
- 2026-12-02T01:01:38Z rosy-navy-stoat doing → review
- 2026-12-02T01:07:11Z open-silver-kestrel: changed notes
- 2026-12-02T01:07:11Z open-silver-kestrel review → done
