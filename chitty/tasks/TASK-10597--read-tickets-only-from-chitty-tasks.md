---
title: Read tickets only from `chitty/tasks/`
status: done
labels:
  - needs-minor
depends_on:
  - TASK-10572
created: 2026-12-21
moved_from: TASK-SD6H97
---

## Description

Once `chitty init` moves tickets from old folders such as `chitty/human/` into `chitty/tasks/` (`TASK-10572`), no repository needs Chitty to read other folders. Remove that support, which `TASK-280` and earlier tickets added.

- Tickets are read only from `chitty/tasks/` and `chitty/tasks/archive/`, in the working tree and in Git branches. `Repo.discovered_contexts()` goes, and its callers use the one configured folder. The rule in `chitty fix` that sets `owner: human` in `chitty/human/` goes too.
- Tickets must not vanish silently. Whole-repository `chitty check` reports an error for each other folder on disk under `chitty/` that holds ticket files, directly or in its `archive/`. The error names the folder and says to run `chitty init`, which moves them. Empty folders and hidden files are not errors.
- `chitty init` keeps its own search for old folders, so a repository can upgrade from any older version.

Accepted: copies in old folders on Git branches are not read. If `main` has the ticket, Chitty shows `main`'s copy; if not, it reports no such ticket. The file stays in Git, and once the branch is checked out or merged, `chitty check` reports its folder. `chitty run` never worked on these tickets, so such branches are rare.

Keep: reading and cleaning up old `[contexts.*]` settings, and `is_ticket_path` in `src/chitty/land.py`, which only sorts changed paths and must still recognise old ones.

Tests that put tickets in other folders only to check that they are read should go, such as most of `tests/test_unconfigured_directories.py`, `tests/test_discovered_contexts.py` and `tests/test_discovered_contexts_cache.py`. Tests that use such a folder for another purpose should use `chitty/tasks/`. Update `docs/plan/config.md`, `ids.md`, `layout.md` and `docs/reference.md` where they describe other folders.

Out of scope: renaming the `Context` class (`TASK-10574`, which is smaller after this).

No property test: this removes code, and the new error has a small fixed set of cases, listed below.

## Acceptance Criteria

- [x] `tests/test_old_folders.py::test_check_reports_tickets_in_other_folders`: with a ticket in `chitty/other/` and one in `chitty/more/archive/`, `chitty show` finds neither, and `chitty check` exits non-zero with an error for each folder that mentions `chitty init`. After `chitty init`, `chitty check` passes and `chitty show` finds both.
- [x] `tests/test_old_folders.py::test_check_ignores_folders_without_tickets`: a regression test that `chitty check` passes with an empty `chitty/other/` and a `chitty/more/` holding only `.DS_Store`.
- [x] `tests/test_old_folders.py::test_branch_copy_in_old_folder_is_not_read`: with `old_prefixes = ["HUMAN"]`, `HUMAN-1` in `chitty/tasks/` on `main`, and branch `human-1`, which moves that file to `chitty/human/` and changes it, `chitty show HUMAN-1` on `main` shows `main`'s text. For `HUMAN-2`, which exists only in `chitty/human/` on branch `human-2`, `chitty show` fails.
- [x] `git grep discovered_contexts -- src tests` finds nothing, and `make check test` passes.

## Plan

Replace legacy directory discovery with the configured task context, retain init migration, add whole-repository diagnostics and acceptance tests, update affected tests and documentation, then run formatting and checks.

## Notes

### 2026-12-22T16:28:11Z mellow-amber-marten

Acceptance tests on the original code: old-folder check and branch-copy tests fail; empty-folder regression passes. The branch test initially changed a section heading too, so it will change only the body.

### 2026-12-22T16:33:46Z mellow-amber-marten

Partial implementation committed as e4db4324a: acceptance tests pass, and make check passes. Full make test had 50 failures, mostly fixtures relying on old folders; branch deletion regressions were subsequently fixed and the focused deletion test now passes. Remaining work: update affected tests and the four requested docs, investigate other failures including old-folder migration with an unresolved dependency and performance scan counts, rerun make check test, and review branch-change behavior. Ticket remains doing; not ready for review.

### 2026-12-22T16:34:49Z mellow-amber-marten

Full-suite property failures on the partial implementation are deterministic obsolete fixtures, not retries: test_lists_exactly_tickets_needing_a_person generated a human-owned ticket in chitty/human and found 0 instead of 1; test_id_matches_path generated configured=False and could not find TASK-1. Updating those fixtures for the new single-folder rule.

### 2026-12-22T16:41:21Z mellow-amber-marten

Baseline verification harness mistake: running tests/test_old_folders.py from an archived parent with PYTHONPATH set to the archive root reported 3 passed because the editable install imported the current checkout, not the archive src. Correcting the import path to include archive/src; this was a harness error, not a flaky test.

### 2026-12-22T16:41:42Z mellow-amber-marten

Corrected baseline test with archived parent on PYTHONPATH: criterion 1 fails because show reads OLD-1, criterion 3 fails because show prints Branch text; the empty-folder regression passes.

### 2026-12-22T16:46:45Z mellow-amber-marten

Full make check test: all 2357 tests and 791 subtests passed, but the coverage floor failed (94.33% versus 94.35%) after obsolete tests were removed. Added focused tests for non-ticket old-folder files, a branch with both old and current copies, and multiple provisional links on a ticket branch before repeating verification.

### 2026-12-22T16:50:23Z mellow-amber-marten

After adding those cases, make check and all 2360 tests plus 791 subtests passed, but coverage remained just below the floor (94.3434% versus 94.3507%). Restored the renumber CLI safety test using a branch-owned ticket instead of the removed old-folder behavior.

### 2026-12-22T16:53:31Z mellow-amber-marten

Decided: old-folder entries with invalid ticket filenames -> ignore them in check, because init cannot migrate them as tickets either. When a branch has both an old-folder copy and a tasks copy, read the tasks copy; preserve genuine branch deletions. The dirty-upgrade test now writes a genuinely unrelated ticket, since a dependency on an unmigrated ticket is no longer resolvable.

### 2026-12-22T17:07:48Z nimble-yellow-eel

Reviewed: implementation and complete diff checked.
1: pass - test_check_reports_tickets_in_other_folders passes; on merge base it fails because show returns OLD-1 from the old folder.
2: pass - test_check_ignores_folders_without_tickets passes in make test.
3: pass - test_branch_copy_in_old_folder_is_not_read passes; on merge base it fails because show returns Branch text.
4: pass - git grep discovered_contexts -- src tests found nothing; make check test passed (2372 tests, 791 subtests, 94.37% coverage).

## Summary

Ticket discovery now reads only the tasks and archive folders; whole-repository checks flag old folders and init still migrates them. Updated branch handling, fixtures and documentation. make check test passed: 2361 tests, 791 subtests, 94.37% coverage. The new behavior tests for criteria 1 and 3 fail on the parent implementation; the empty-folder regression passes there.

## History

- 2026-12-21T20:44:24Z plan-loop → planning
- 2026-12-21T20:45:30Z plan-loop planning → cold-read
- 2026-12-21T20:45:55Z plan-loop: cold read
- 2026-12-21T20:45:56Z plan-loop cold-read → planning
- 2026-12-21T20:46:32Z plan-loop: changed description, acceptance criteria
- 2026-12-21T20:46:33Z plan-loop planning → cold-read
- 2026-12-21T20:47:14Z plan-loop: cold read
- 2026-12-21T20:47:15Z plan-loop cold-read → planning
- 2026-12-21T20:48:25Z plan-loop: changed acceptance criteria
- 2026-12-21T20:48:28Z plan-loop planning → to-approve
- 2026-12-21T20:48:32Z plan-loop: renumbered from TASK-SD6H97
- 2026-12-21T21:50:56Z human to-approve → todo
- 2026-12-22T16:20:39Z mellow-amber-marten todo → doing
- 2026-12-22T16:26:25Z mellow-amber-marten: ran work with agent_command
- 2026-12-22T16:26:44Z mellow-amber-marten: wrote the plan
- 2026-12-22T16:28:11Z mellow-amber-marten: changed notes
- 2026-12-22T16:33:46Z mellow-amber-marten: changed notes
- 2026-12-22T16:34:49Z mellow-amber-marten: changed notes
- 2026-12-22T16:41:21Z mellow-amber-marten: changed notes
- 2026-12-22T16:41:42Z mellow-amber-marten: changed notes
- 2026-12-22T16:46:45Z mellow-amber-marten: changed notes
- 2026-12-22T16:50:23Z mellow-amber-marten: changed notes
- 2026-12-22T16:53:31Z mellow-amber-marten: changed notes
- 2026-12-22T16:54:07Z mellow-amber-marten: changed summary; ticked acceptance criteria
- 2026-12-22T16:57:12Z mellow-amber-marten: changed owner
- 2026-12-22T16:57:12Z mellow-amber-marten doing → review
- 2026-12-22T17:03:51Z nimble-yellow-eel: ran review with agent_command
- 2026-12-22T17:07:48Z nimble-yellow-eel: changed notes
- 2026-12-22T17:07:48Z nimble-yellow-eel review → done
