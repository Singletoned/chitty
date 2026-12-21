---
title: Read tickets only from `chitty/tasks/`
status: todo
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

- [ ] `tests/test_old_folders.py::test_check_reports_tickets_in_other_folders`: with a ticket in `chitty/other/` and one in `chitty/more/archive/`, `chitty show` finds neither, and `chitty check` exits non-zero with an error for each folder that mentions `chitty init`. After `chitty init`, `chitty check` passes and `chitty show` finds both.
- [ ] `tests/test_old_folders.py::test_check_ignores_folders_without_tickets`: a regression test that `chitty check` passes with an empty `chitty/other/` and a `chitty/more/` holding only `.DS_Store`.
- [ ] `tests/test_old_folders.py::test_branch_copy_in_old_folder_is_not_read`: with `old_prefixes = ["HUMAN"]`, `HUMAN-1` in `chitty/tasks/` on `main`, and branch `human-1`, which moves that file to `chitty/human/` and changes it, `chitty show HUMAN-1` on `main` shows `main`'s text. For `HUMAN-2`, which exists only in `chitty/human/` on branch `human-2`, `chitty show` fails.
- [ ] `git grep discovered_contexts -- src tests` finds nothing, and `make check test` passes.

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
