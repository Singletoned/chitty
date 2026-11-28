---
title: Take sequential ticket numbers only from main's files
status: done
labels:
  - epic:TASK-376
depends_on:
  - TASK-389
created: 2026-11-18
---

## Description

Under the new ticket state model (`docs/plan/ticket-state.md`, "Planning decisions"; on branch `plan/ticket-state` until it lands on `main`), only `main` hands out sequential ticket numbers; everywhere else new tickets get provisional IDs (`TASK-389`). So the next number needs only `main`'s own ticket files. Today `Repo.next_number` in `src/chitty/store.py` also reads every local and remote-tracking ref's history (`self._history()`, from `git.historical_files`), which is slow, conflicts with work in containers that cannot see every branch, and is the last reason except reads (`TASK-378`) to keep that scan.

Starts after `TASK-389` lands: then `Repo.new_id` exists and is the only caller of `next_number` for `add`, `move` and `renumber`, and it never calls it off `main`.

Decisions:

- `Repo.next_number(context)` counts only the ticket files in this checkout's active and archive directories of that context (committed or not), plus `_deleted_numbers` when `archive = "delete"`, as today. Remove its loop over `self._history()`. Leave `_history()` and `git.historical_files` in place for the reads; `TASK-386` deletes them.
- Order inside `next_number`: the `random_ids` branch first, then the off-`main` check, then the sequential number.
- For a sequential context, `next_number` raises `ChittyError` when the checkout is off `main` as `TASK-389` defines it (inside Git, current branch not the main branch, including detached `HEAD`); outside Git it never raises. After `TASK-389`, `Repo.new_id` never calls it there, so a call off `main` is a bug that must not hand out a clashing number. Only a direct call can reach it, so the test calls `Repo.next_number` directly.
- Contexts with `random_ids = true` now avoid only numbers in this checkout's files, not those on other branches: a clash among 90 million numbers is accepted. Update `tests/test_backlog_context.py` `test_retries_a_number_used_only_on_another_branch` to assert that a number used only on `other` is now returned; `test_retries_a_number_already_used` still passes unchanged. Update `tests/test_store.py` `test_numbers_count_committed_tasks_on_another_branch` (as `TASK-389` left it) to expect `main`'s next number to ignore the file on `other`.
- Out of scope: `_deleted_numbers` (it reads `git log --all` and already refuses a shallow clone; leave it, so delete mode still counts numbers deleted on any branch and does not work in a shallow container), and renumbering (`TASK-391`).
- In `docs/plan/ids.md`, replace the `n is unpadded` bullet and the `random_ids` bullet's last sentence ("Random IDs cannot collide across branches, so only `main` hands out sequential ones.") with the text in this block:

```text
- `n` is unpadded: one above the highest number in the ticket files of the
  main checkout, active or archived, committed or not (with
  `archive = "delete"`, also numbers deleted on any branch). Only `main`
  hands out sequential numbers; elsewhere new tickets get provisional IDs.
- Random IDs avoid the numbers in this checkout's files only; a clash with
  another branch is possible but unlikely and accepted.
```

Tests: real-Git tests in a new `tests/test_next_number_main.py`, inheriting `CliTestCase` from `tests/test_cli.py`, with `git init -b main`. Ticket files are `chitty/tasks/TASK-<n>--<slug>.md`. Make `feature` with a committed `TASK-50` file (`git switch -c feature`, write, commit, `git switch main`), and `origin/other` from a commit adding `TASK-60` on a temporary branch, then `git update-ref refs/remotes/origin/other <that commit>` and delete the temporary branch. No property: a fixed set of places a number can live (committed on `main`, uncommitted in the main checkout, archived, on another local branch, on a remote-tracking branch), each listed in the criteria and tested.

## Acceptance Criteria

- [ ] On `main` with `TASK-3` its highest ticket, a local branch `feature` with a committed `TASK-50` and a remote-tracking branch `origin/other` with a committed `TASK-60` (neither on `main`): `chitty add` gives `TASK-4`; the test fails before the change
- [ ] Regression guard (passes before too): an uncommitted new `TASK-7` in the main checkout and an archived `TASK-9` on `main` are counted: `chitty add` gives `TASK-10`
- [ ] A direct `Repo.next_number` call for a sequential context raises `ChittyError` in a linked worktree on `feature`, in the main checkout switched to `feature`, and on a detached `HEAD` (each fails before the change); regression guards that pass before too: outside Git it returns a number, and for a `random_ids` context on `feature` it returns a number
- [ ] `docs/plan/ids.md` has the replacement text from the Description; the two updated tests pass; regression guard: with `archive = "delete"`, a number deleted on another branch is still counted; `make check` passes

## Plan

Remove history scanning from Repo.next_number while retaining checkout files and delete-mode deleted-number handling. Make sequential allocation fail off main (but allow random contexts first), document main-only sequential IDs, update the two existing regression tests, and add focused real-Git coverage for main, worktree/branch/detached states and checkout-local files. Run focused tests, make format, make check, then commit implementation with Task: TASK-379.

## Notes

Review failed (tests): Add a real-Git main checkout to the checkout-file regression test; this is a newly discovered coverage gap, with no earlier review note.
1: pass - make check passed; test_add_ignores_other_local_and_remote_branches on the pre-change store printed TASK-61 != TASK-4.
2: fail - test_add_counts_uncommitted_and_archived_numbers passes in make check but never calls init_git, so it exercises outside Git, not main. Initialize and commit a main checkout before creating the uncommitted TASK-7 and archived TASK-9, and verify TASK-10.
3: pass - make check passed. With the pre-change store, the feature and linked-worktree assertions printed ChittyError not raised; rerunning the detached assertion independently also printed ChittyError not raised. The outside-Git guard and an independently run random-context guard printed OK on the pre-change store.
4: pass - make check printed 669 tests OK, including the two updated tests and delete-mode guard; inspected docs/plan/ids.md for the requested replacement.

Review follow-up: initialized a committed main checkout before adding uncommitted TASK-7 and archived TASK-9, so the checkout-file regression now exercises the stated main-branch behavior. The focused test passes. make check reports 669 tests OK, Ruff and Pyright clean; its output contains an expected fixture-level chitty run configuration error.

Reviewed: The earlier criterion 2 coverage gap is resolved by initializing and committing main before creating the checkout files.
1: pass - make check printed 669 tests OK; prior review ran test_add_ignores_other_local_and_remote_branches against the pre-change store and printed TASK-61 != TASK-4.
2: pass - make check printed 669 tests OK; test_add_counts_uncommitted_and_archived_numbers now initializes committed main and asserts TASK-10.
3: pass - make check printed 669 tests OK; prior review ran the pre-change store and observed ChittyError not raised for feature, linked worktree and detached HEAD; outside-Git and random guards printed OK.
4: pass - make check printed 669 tests OK, Ruff clean and Pyright clean; the updated tests and delete-mode regression ran; inspected docs/plan/ids.md for the replacement.

## Summary

Review follow-up: fixed checkout-file regression to use a real committed main checkout. Verification: focused regression test passes; make check reports 669 tests, Ruff and Pyright clean. Implementation commits: 354fc719 and cada6327; coverage commit: see current branch history. No follow-ups.

## History

- 2026-11-18T16:20:05Z lively-quartz-crane → backlog
- 2026-11-18T16:20:29Z lively-quartz-crane: changed title
- 2026-11-18T16:23:18Z lively-quartz-crane: changed dependencies
- 2026-11-18T16:27:09Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T16:27:09Z lively-quartz-crane backlog → planning
- 2026-11-18T16:28:40Z lively-quartz-crane: changed dependencies, description
- 2026-11-18T16:40:30Z lively-quartz-crane planning → cold-read
- 2026-11-18T16:43:04Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T16:43:04Z lively-quartz-crane cold-read → planning
- 2026-11-18T16:43:06Z lively-quartz-crane planning → cold-read
- 2026-11-18T17:47:43Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T17:47:43Z lively-quartz-crane cold-read → planning
- 2026-11-18T17:47:45Z lively-quartz-crane planning → todo
- 2026-11-18T22:51:32Z zesty-hazel-ibis todo → doing
- 2026-11-18T22:52:39Z zesty-hazel-ibis: wrote the plan
- 2026-11-18T22:57:23Z zesty-hazel-ibis: changed summary
- 2026-11-18T22:57:25Z zesty-hazel-ibis doing → review
- 2026-11-18T22:59:58Z lively-ginger-raven: changed acceptance criteria, notes
- 2026-11-18T22:59:58Z lively-ginger-raven review → doing
- 2026-11-18T23:04:20Z sunny-ginger-falcon: changed notes, summary
- 2026-11-18T23:04:23Z sunny-ginger-falcon doing → review
- 2026-11-18T23:06:14Z witty-jade-vole: changed notes
- 2026-11-18T23:06:14Z witty-jade-vole review → done
