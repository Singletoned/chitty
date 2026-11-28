---
title: Keep `chitty fix` to ticket files read from this checkout
status: done
labels:
  - epic:TASK-376
depends_on:
  - TASK-378
created: 2026-11-18
---

## Description

After `TASK-378`, a ticket in flight is read from its branch, but `chitty fix` (`fix` in `src/chitty/check.py`) still scans and rewrites this checkout's ticket files. In the main checkout it can rewrite `main`'s stale copy of an in-flight ticket, a write on `main` for a ticket with a branch, which the new model forbids (`docs/plan/ticket-state.md`, on branch `plan/ticket-state` until it lands on `main`) and which `TASK-377` then reports as changed on both sides.

`TASK-378` and `TASK-504` have landed; `Repo._choose_source` already calls `ticket_source`.

Decisions:

- New `Repo.source_of(task_id) -> str | None` (in `src/chitty/store.py`, beside `TASK-378`'s map): the `ticket_source` result for that ID, as a short ref name (`refs/heads/task-5` gives `task-5`, `refs/remotes/origin/task-7` gives `origin/task-7`, as `SourceCopy.ref` does), or `None` for the working tree. It parses nothing: it uses `_choose_source` (`provisional` from the ID and file names, `TASK-504`). If the root is not a Git repository, `source_of` returns `None` without calling Git, as `source_copy` does (`tests/test_check.py` `test_fix_reports_unresolved_problems_without_writing` runs without Git and must still pass). Errors from `ticket_source` (diverged branches, a ticket changed on both sides) propagate.
- `fix` (which scans files with `scan`, not `Repo`) asks `source_of` for each scanned file's ID (from its filename), only for files inside the `paths` filter whose name `scan` accepts and whose content parses. A file that fails to scan or parse gets no `skipped` warning: it goes to the existing repair loop and `check`, as today. It repairs the file only when `source_of` is `None` and the file is the only scanned working-tree file with that ID (count, by filename, every scanned working-tree ticket name in every context's active and archive directories, regardless of the `paths` filter and of whether the content parses; do not call `Repo.find`, which raises on duplicates). Decided 2026-11-21: when two or more working-tree files share an ID, `fix` cannot tell which is authoritative, so it repairs none of them and adds `Problem(path, "skipped: <ID> is used by more than one file", "warning")` for each one within the `paths` filter (the duplicate warning applies only when `source_of` is `None`; when the ticket is read from a ref, each of its files gets the `skipped: read from <ref>` warning instead); `check` keeps reporting the duplicate as an error. Files that fail to scan or parse are left to the existing repair loop and to `check`, exactly as today (`tests/test_check.py` `test_fix_reports_unresolved_problems_without_writing` must still pass). Any other file (read from another ref, or absent from the map, for example `main`'s copy of a ticket whose slug changed on its branch) is not repaired and is reported as a warning `Problem(path, "skipped: read from <ref>", "warning")` in `fix`'s problems list (the second element it returns), only for files within the `paths` filter; `errors()` ignores warnings and the CLI already prints problems. In a ticket worktree this also skips tickets read from `main`: intended.
- Errors from `source_of` propagate; never catch them in the existing `except ChittyError: continue`. A diverged ticket therefore stops `fix`, loudly, as decided. Relies on `TASK-378`'s contract that a working-tree read has `branch is None`, including on the ticket's own branch.
- Decided 2026-11-21: a numbered ticket file that exists only in a ticket worktree (for example `TASK-10` made by hand in the `task-5` worktree) is not authoritative, because only `main` hands out numbers. `source_of` gives `main`, so `fix` skips it with `skipped: read from main`, matching `show`. A provisional ticket created there (`TASK-K7Q2MX`) is read from the working tree and repaired.
- A `ChittyError` from `fix` reaches the CLI's existing error handling, which prints `Error: ...` and exits 1, as other commands do. An undecodable (non-UTF-8) ticket file may stop `fix` with a traceback, as it does today: out of scope.
- `chitty check` keeps checking every file in this checkout, as a file-format check.

Tests: real-Git tests in a new `tests/test_fix_sources.py`, inheriting `CliTestCase` from `tests/test_cli.py`, with `git init -b main`. The fixable defect is a lower-case reference, `depends_on: [task-3]`, which `fix` rewrites to `TASK-3`; `main`'s copy of an in-flight ticket is committed directly with Git. No property: a fixed set of file sources, each in the criteria.

## Acceptance Criteria

- [x] In the main checkout, with `main`'s copy of `TASK-5` holding `depends_on: [task-3]` committed before `task-5` is created, and `task-5` then getting its own commit changing only another file (so `main`'s copy is unchanged since the split and the branch is ahead), `chitty fix` leaves `main`'s file byte-identical, lists a `skipped: read from task-5` warning and leaves `HEAD` unchanged (fails before the change); the same defect in a ticket with no branch is rewritten to `TASK-3` (passes before and after); with `main`'s copy named `TASK-5--old.md` and `task-5` renaming it to `TASK-5--new.md` (committed on the branch), `chitty fix` leaves `TASK-5--old.md` byte-identical with the same `skipped: read from task-5` warning; `chitty fix chitty/tasks/<the no-branch ticket's file>` (a path filter that excludes `TASK-5`) lists no `TASK-5` warning (a guard: it passes before the change too)
- [x] In a linked worktree of `task-5` (`git branch task-5`, then `git worktree add <tmp>/task-5 task-5`; there commit a title change to `TASK-5`, then write `depends_on: [task-3]` into its `TASK-5` file uncommitted, and add an uncommitted malformed file `chitty/tasks/TASK-9--bad.md` containing `not frontmatter`), `chitty fix` run from that worktree repairs `TASK-5`'s file to `TASK-3`, lists `skipped: read from main` warnings for `main`'s tickets (these warnings fail before the change; the repair passes before and after), and reports `TASK-9--bad.md` as an error exactly as `fix` reports it on `main` today, leaving it unchanged; a provisional `chitty/tasks/TASK-K7Q2MX--new.md` holding `depends_on: [task-3]`, created uncommitted in that worktree, is repaired (a guard: it passes before and after)
- [x] In the main checkout, with local `task-7` and `origin/task-7` (made by `git update-ref`) at sibling commits, both ahead of `main` and each changing `TASK-7`, `chitty fix` exits 1 naming both; `make check` passes
- [x] In the main checkout, with `chitty/tasks/TASK-6--a.md` and `chitty/tasks/TASK-6--b.md` (both `depends_on: [task-3]`, no `task-6` branch): `chitty fix` leaves both byte-identical and lists `skipped: TASK-6 is used by more than one file` for each, and `chitty check` still exits 1 reporting the duplicate. Record in a note what `fix` does there on `main` before the change; if it already leaves both files unchanged, the byte-identical part is a guard, and the warnings must fail before; `chitty fix chitty/tasks/TASK-6--a.md` lists only `TASK-6--a.md`'s warning and leaves both files byte-identical

## Plan

Add real-Git regression coverage for source selection, duplicates and filtered diagnostics; expose unparsed source selection in Repo, then gate repairs by source and duplicate counts while preserving parse errors and check behavior. Run fix, format and full checks before handoff.

## Notes

The duplicate-file requirement cannot be implemented as written: `Repo.find(id)` calls `lookup`, `source_copy`, and `_parse_source_copy`, which raises `ChittyError` whenever the selected source has more than one file. It does not resolve one working-tree file, so there is no first file to repair and second file to skip. Please decide whether duplicates should all be skipped or how an authoritative file is selected, and specify a regression fixture, action, and assertions for that choice (including the warning and `check` diagnostics). The ticket also requires path-filtered warnings and skipping a stale main filename absent from the selected branch, but describes no regression fixture, action, and assertions for either behavior; please specify those tests. No implementation was started and verification remains unfinished.

Planner 2026-11-21: decided duplicates are all skipped with a warning; `fix` no longer uses `Repo.find`. Added tests for the stale `main` filename, the path filter and duplicates (criteria 1 and 4).

Planner 2026-11-21, after the cold read: `source_of` parses nothing and gives short ref names; the duplicate count covers every scanned name regardless of `paths` or parsing; concrete worktree fixture for criterion 2; a filtered duplicate case.

Planner 2026-11-21, after the second read: `source_of` is `None` without Git; only files that scan and parse get a `skipped` warning; the duplicate warning applies only to working-tree sources. Not taken: a property over branch states. The per-file decision is a handful of cases, each in the criteria. Undecodable (non-UTF-8) ticket files are out of scope.

Planner 2026-11-21, after the third read: decided that a numbered ticket existing only in a ticket worktree is skipped as `read from main`, and a provisional one there is repaired (guard added). Error exit, undecodable files and the guard labels clarified. These are decisions and labels, not a design change, so no split.

Regression tests fail against the unfixed code: it repairs both duplicate files and the stale main copy, omits source warnings and does not stop for diverged refs. The worktree repair and provisional repair were observed passing before the fix.

Reviewed: Full diff inspected; no additional property warranted for the specified source cases. `make check` printed `Ran 936 tests` and `OK`. Running `tests.test_fix_sources` with the pre-implementation source from `5c85a3ed^` printed `FAILED (failures=5)`; the same tests pass in `make check`.
1: pass - `test_main_copy_with_branch_ahead_on_other_file` and `test_main_branch_and_renamed_file` pass; both failed against the pre-implementation source, which printed that it rewrote TASK-5.
2: pass - `test_worktree_sources_and_malformed` passes; against the pre-implementation source it failed for missing `skipped: read from main`, while printing the own and provisional repairs and malformed-file error.
3: pass - `test_diverged_refs_fail` passes and `make check` printed `OK`; against the pre-implementation source it failed because fix exited 0 rather than 1.
4: pass - `test_duplicate_files_and_filter` passes; against the pre-implementation source it failed for missing warnings and printed that both duplicate files were rewritten, consistent with the worker note.

## Summary

Implemented source-aware repairs and duplicate safeguards. Real-Git regression tests failed before the fix and pass after it; make check passes (926 tests). No follow-ups.

## History

- 2026-11-18T16:38:05Z lively-quartz-crane → backlog
- 2026-11-18T16:39:35Z lively-quartz-crane: changed dependencies, description, acceptance criteria
- 2026-11-18T16:39:35Z lively-quartz-crane backlog → planning
- 2026-11-18T16:40:44Z lively-quartz-crane planning → cold-read
- 2026-11-18T17:51:22Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T17:51:22Z lively-quartz-crane cold-read → planning
- 2026-11-18T17:51:24Z lively-quartz-crane planning → cold-read
- 2026-11-18T17:55:48Z lively-quartz-crane: changed title, dependencies, description, acceptance criteria
- 2026-11-18T17:55:48Z lively-quartz-crane cold-read → planning
- 2026-11-18T17:56:16Z lively-quartz-crane planning → cold-read
- 2026-11-18T17:58:19Z lively-quartz-crane: changed dependencies, description
- 2026-11-18T17:59:10Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T17:59:10Z lively-quartz-crane cold-read → planning
- 2026-11-18T17:59:14Z lively-quartz-crane planning → cold-read
- 2026-11-18T18:00:54Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T18:00:54Z lively-quartz-crane cold-read → planning
- 2026-11-18T18:00:56Z lively-quartz-crane planning → todo
- 2026-11-21T13:05:19Z brisk-hazel-crane todo → doing
- 2026-11-21T13:07:18Z brisk-hazel-crane: changed owner, notes
- 2026-11-21T13:07:18Z brisk-hazel-crane doing → planning
- 2026-11-21T13:09:22Z sunny-ebony-kestrel: changed description, acceptance criteria, notes
- 2026-11-21T13:09:22Z sunny-ebony-kestrel planning → cold-read
- 2026-11-21T13:11:27Z sunny-ebony-kestrel: changed description, acceptance criteria, notes
- 2026-11-21T13:13:52Z sunny-ebony-kestrel: changed description, notes
- 2026-11-21T13:13:52Z sunny-ebony-kestrel cold-read → todo
- 2026-11-21T13:14:10Z sunny-ebony-kestrel todo → cold-read
- 2026-11-21T13:17:30Z sunny-ebony-kestrel: changed description, acceptance criteria, notes
- 2026-11-21T13:17:30Z sunny-ebony-kestrel cold-read → todo
- 2026-11-21T13:24:58Z lively-teal-eel todo → doing
- 2026-11-21T13:27:41Z lively-teal-eel: wrote the plan
- 2026-11-21T13:28:47Z lively-teal-eel: changed notes
- 2026-11-21T13:31:30Z lively-teal-eel: changed summary; ticked acceptance criteria
- 2026-11-21T13:31:31Z lively-teal-eel doing → review
- 2026-11-21T13:36:29Z tidy-navy-stoat: changed notes
- 2026-11-21T13:36:29Z tidy-navy-stoat review → done
