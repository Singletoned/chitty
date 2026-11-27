---
title: Read only the own ticket's file from each ticket branch
status: done
priority: high
created: 2026-11-26
provisional: true
---

## Description

`Repo._ref_files` (`src/chitty/store.py`) calls `git.files_at` for `main` and for each `task-<n>` branch (local or remote-tracking). Each call runs `ls-tree` and then reads every blob under `chitty/` with its own `git cat-file --batch`. On this repository that is 14 refs × about 770 files, 1.3 s of `chitty list` (2026-11-26). Every reader of a ticket branch's files uses only that branch's own ticket: `_collect_ticket_ids` and `discovered_contexts` filter to it, and `_ref_ticket_files(ref, id)` is only called with the branch's own ID (`_source_files`, `_choose_source`, `_require_current_version`).

Change: keep one `ls-tree` per ref, which supplies the file names. For a ticket branch, read the contents only of the files that `_ref_ticket_index` would index under that branch's own ID. Use the same path-shape and name rule (`chitty/<context>/<file>` or `chitty/<context>/archive/<file>`), factored into one helper that both use. The helper skips hidden entries (`ids.is_hidden_entry`, such as `.gitkeep`) before parsing, as `_collect_ticket_ids` does today, so a hidden file on `main` still does not raise. Read the blobs of every ref, `main` included, in one `git cat-file --batch` run. In `src/chitty/git.py`, replace `files_at` (its only caller is `_ref_files`) with a function returning `(path, object_id)` entries for one ref, and read the chosen objects with the existing `_read_blobs`. Keep its error messages. File names that do not parse are still skipped on ticket branches, and on `main` they still raise in `_collect_ticket_ids`.

The `_ref_files` mapping keeps its shape (ref to `(path, content)` pairs). On ticket branches it now holds only the own ticket's files; `_collect_ticket_ids` and `discovered_contexts` already ignore the rest.

Out of scope: the per-branch ancestry and diff calls in `_choose_source` (TASK-604).

## Acceptance Criteria

- [ ] A test in `tests/test_list_performance.py` counts `trace: built-in: git cat-file` lines under `GIT_TRACE` for `chitty list` in a committed fixture with 1 and with 3 unmerged `task-<n>` branches (built like `TestScanCounts._fixture`), each changing its own ticket. It asserts the counts are equal, and it fails before the change (2 and 4 runs today)
- [ ] A test commits, on branch `task-2` only, a ticket file for `TASK-1` that is not valid UTF-8. It asserts that `Repo.open(root).lookup` of `TASK-1` and of `TASK-2` both succeed, `TASK-2` with the title of its branch copy. It fails before the change (`Git file is not UTF-8`)
- [ ] Regression tests: `TestScanCounts` and `test_ref_files_with_unparseable_names_are_skipped` in `tests/test_list_performance.py`, and `tests/test_property_hidden_entries.py`
- [ ] Regression tests: `TestScanCounts` and `test_ref_files_with_unparseable_names_are_skipped` in `tests/test_list_performance.py`

## Plan

List tree entries per ref, select only each ticket branch’s own matching paths using a shared path parser, and batch-read selected blobs across refs. Add trace-count and invalid UTF-8 regression tests, verify they fail first, then run formatting and checks.

## Notes

Before the fix, the new trace test failed with 2 versus 4 cat-file runs, and the unrelated invalid UTF-8 blob test failed with Git file is not UTF-8.

The removed files_at also had direct tests in tests/test_git.py; updating them to exercise tree entries and batched blob reading preserves coverage.

Reviewed: implementation and complete diff inspected; make check passed lint and type checks but timed out during the full test suite. Targeted tests passed.
1: pass - test_cat_file_runs_are_constant_in_branch_count passed; on merge-base with test applied it failed with 2 != 4.
2: pass - test_other_ticket_branch_blob_need_not_be_utf8 passed; on merge-base with test applied it failed with Git file is not UTF-8.
3: pass - .venv/bin/pytest -q tests/test_list_performance.py tests/test_property_hidden_entries.py passed.
4: pass - .venv/bin/pytest -q tests/test_list_performance.py passed.

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-snywdv`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-snywdv or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Rebased onto main, preserving both independent store helpers; make install and make check passed. TASK-10068, which fixes the earlier landing failure, is done.

Reviewed: complete diff inspected; make check passed (1364 tests).
1: pass - trace-count test passes; on merge-base with test applied, pytest failed with 2 != 4.
2: pass - invalid UTF-8 branch test passes; on merge-base with test applied, pytest failed with Git file is not UTF-8.
3: pass - make check includes TestScanCounts, test_ref_files_with_unparseable_names_are_skipped and tests/test_property_hidden_entries.py.
4: pass - make check includes TestScanCounts and test_ref_files_with_unparseable_names_are_skipped.

## Summary

Batch-read main and own-ticket branch blobs in one Git process, sharing path parsing and preserving invalid-name handling. Added trace-count and invalid UTF-8 tests; both failed before the change. make check passed.

## History

- 2026-11-26T21:57:05Z youthful-lilac-heron → cold-read
- 2026-11-26T22:00:23Z youthful-lilac-heron: changed description, acceptance criteria
- 2026-11-26T22:03:06Z youthful-lilac-heron: changed description, acceptance criteria
- 2026-11-26T22:03:06Z youthful-lilac-heron cold-read → todo
- 2026-11-26T23:32:12Z golden-khaki-vole todo → doing
- 2026-11-26T23:36:37Z golden-khaki-vole: wrote the plan
- 2026-11-26T23:37:07Z golden-khaki-vole: changed notes
- 2026-11-26T23:38:03Z golden-khaki-vole: changed notes
- 2026-11-26T23:43:56Z golden-khaki-vole: changed summary
- 2026-11-26T23:45:54Z golden-khaki-vole doing → review
- 2026-11-26T23:51:41Z vivid-bronze-yellowhammer: changed notes
- 2026-11-26T23:51:41Z vivid-bronze-yellowhammer review → done
- 2026-11-26T23:55:00Z vivid-bronze-yellowhammer: changed notes
- 2026-11-26T23:55:00Z vivid-bronze-yellowhammer done → error
- 2026-11-27T08:55:33Z mellow-amber-wren: changed notes
- 2026-11-27T11:28:37Z jolly-silver-stoat: changed notes
- 2026-11-27T11:28:37Z jolly-silver-stoat error → review
- 2026-11-27T22:50:23Z brisk-lilac-newt: changed notes
- 2026-11-27T22:50:23Z brisk-lilac-newt review → done
