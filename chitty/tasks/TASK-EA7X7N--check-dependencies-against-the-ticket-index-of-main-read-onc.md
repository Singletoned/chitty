---
title: Check dependencies against the ticket index of `main` read once per command
status: done
priority: high
created: 2026-11-26
provisional: true
---

## Description

`store._dependency_is_done` (`src/chitty/store.py`) loops over every ticket file on `main` in the dependency's context and parses each file name, once for each dependency it checks. `chitty list` checks each dependency twice (`blocking_ids_for` and `list_marker`, both through `_selection_facts`), so the work grows with tickets × dependencies: on this repository on 2026-11-26 that came to 255,000 `ids.parse_filename` calls, and `_dependency_is_done` took about 5 s of `chitty list`. The files come from `Repo._main_files_for`, which reads `main`'s ticket blobs again (`git.main_files`, one `ls-tree` and one `cat-file` per context), although `Repo._ref_files()` has already read them.

Change:

- In `_dependency_is_done`, get the dependency's files on `main` from `repo._ref_ticket_files(f"refs/heads/{main}", dependency_id)`, which is indexed by ID once per `Repo`. Treat "no `main` ref in `repo._ref_files()`" as today's `main_files is None` case. Parse the returned file there as today, keeping its error text `refs/heads/<main>:<path>: <error>`. Archived or `done` counts as done, and more than one file raises `<id> is used by more than one file`. Drop the `repo.context_of` call: it only built the directory list.
- In `_ticket_action`, replace the `_main_files_for(main_branch, ())` check with the same "is there a `main` ref" check.
- Delete `git.main_files`, `Repo._main_files_for` and the `_main_files` cache (including its line in `_invalidate`).

Accepted differences: `_ref_ticket_index` looks in every `chitty/<context>/` directory, so a copy of the same ID in another context on `main` now raises `is used by more than one file`, as `_source_files` already does. `main` is read once per `Repo` (the snapshot used for source selection), not again at each dependency check. A file whose name does not parse on `main` is already reported by `Repo._collect_ticket_ids` before any dependency is checked.

Out of scope: reading ticket-branch blobs and the Git calls in source selection (separate tickets).

## Acceptance Criteria

- [x] A test in `tests/test_list_performance.py` counts calls to `chitty.ids.parse_filename` (wrap it, as `COUNT_SCANS` wraps `store.scan`) during `chitty list` in a committed Git fixture where `TASK-2` to `TASK-n` each have `depends_on: [TASK-1]`. It asserts that the count for n = 40 is at most 8 times the count for n = 10. It fails before the change (300 and 4,800 calls today, a ratio of 16)
- [x] `git.main_files`, `Repo._main_files_for` and `Repo._main_files` are gone. Regression tests (these already pass): `test_dependency_check_parses_only_the_dependency`, `test_malformed_other_ticket_on_main_does_not_break_a_dependency`, `test_unmerged_archive_does_not_complete_dependency` and `test_todo_dependency_must_be_done_on_main` in `tests/test_next.py`
- [x] `make check` passes

## Plan

Add and verify a failing dependency-scaling test, then use the existing per-repository main-ref index for dependency and action checks, remove obsolete Git caching, and run formatting and checks.

## Notes

Scaling test fails before the fix: 210 filename parses for 10 tickets and 3240 for 40, exceeding the 8x bound.

Reviewed: implementation and complete diff checked.
1: pass - scaling test passes in make check; on merge-base with the test applied, pytest tests/test_list_performance.py -k dependency_filename_parsing_scales_linearly -q failed with 3240 > 1680 ([210, 3240]).
2: pass - removed symbols verified with rg; all four regression tests pass in make check.
3: pass - make check passed: 1297 tests and 684 subtests.

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-ea7x7n`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-ea7x7n or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Repair: TASK-10068 is done and its fix landed on main in e7089f5dd. The preserved implementation branch is intact; returning it to review so the runner can retry landing with the corrected renumbering behavior. No implementation changes were needed.

Reviewed: complete diff and criteria checked.
1: pass - scaling test passes in make check; applying it to merge-base and running pytest tests/test_list_performance.py -k dependency_filename_parsing_scales_linearly -q fails with 3240 > 1680 ([210, 3240]).
2: pass - rg confirms the obsolete symbols are absent; the four regression tests pass in make check.
3: pass - make check: 1362 passed, 728 subtests passed.

## Summary

Dependency checks use the cached main-ref ticket index; removed redundant Git reads and added a scaling regression test. The new test failed before the fix (210 versus 3240 parses); make check passes.

## History

- 2026-11-26T21:56:46Z youthful-lilac-heron → cold-read
- 2026-11-26T22:00:57Z youthful-lilac-heron: changed description, acceptance criteria
- 2026-11-26T22:01:22Z youthful-lilac-heron cold-read → todo
- 2026-11-26T23:02:57Z plucky-hazel-quail todo → doing
- 2026-11-26T23:06:39Z plucky-hazel-quail: wrote the plan
- 2026-11-26T23:07:05Z plucky-hazel-quail: changed notes
- 2026-11-26T23:11:57Z plucky-hazel-quail: changed summary
- 2026-11-26T23:14:03Z plucky-hazel-quail doing → review
- 2026-11-26T23:20:27Z plucky-maroon-falcon: changed notes; ticked acceptance criteria
- 2026-11-26T23:20:27Z plucky-maroon-falcon review → done
- 2026-11-26T23:24:06Z plucky-maroon-falcon: changed notes
- 2026-11-26T23:24:06Z plucky-maroon-falcon done → error
- 2026-11-27T08:55:31Z mellow-amber-wren: changed notes
- 2026-11-27T11:15:41Z plucky-quartz-otter: changed notes
- 2026-11-27T11:19:53Z plucky-quartz-otter error → review
- 2026-11-27T22:40:20Z honest-white-heron: changed notes
- 2026-11-27T22:40:20Z honest-white-heron review → done
