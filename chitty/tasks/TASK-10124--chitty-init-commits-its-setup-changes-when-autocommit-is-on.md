---
title: '`chitty init` commits its setup changes when `autocommit` is on'
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

In sump, switching a project to the runner meant re-running `chitty init` to refresh the managed `AGENTS.md` block. With `autocommit = true` in `chitty.toml`, `init` still left `AGENTS.md` changed but uncommitted on `main`, and the agent had to move it to a branch by hand. Today the `init` command (`src/chitty/cli.py`) passes a commit message to `init_repo` only with `--autocommit`.

Change: when the config `init` reads or writes has `autocommit = true`, `init` without `--autocommit` commits what it changed, with the message `chitty: upgrade repository setup`, which the automatic setup upgrade already uses. With nothing changed it makes no commit. `--autocommit` keeps its current message. Match the automatic setup upgrade (`Repo._check_setup_version` and `refresh_setup` in `src/chitty/store.py`): take `locks.main_checkout_lock`, and refuse before writing anything when setup files already have uncommitted changes (`_dirty_setup_files`), with the error `refresh_setup` gives, so a person's own edits are never committed under that message.

Out of scope: running `init` in a linked worktree (`TASK-10127`).

## Acceptance Criteria

- [x] In `tests/test_init_workflow.py`, based on `TestUpgradeWorkflow` (run `init` and commit first, as `test_autocommit_upgrade_precedes_add` does): with `autocommit = true`, after the managed block in `AGENTS.md` is edited and committed, `chitty init` restores the block, leaves `git status --porcelain` empty, and makes a commit with subject `chitty: upgrade repository setup`. Fails today.
- [x] Same file: with an uncommitted edit to `chitty.toml`, `chitty init` exits non-zero with `repository setup files have uncommitted changes` and writes and commits nothing. Fails today.
- [x] Regression tests in the same file: with nothing to change, `chitty init` makes no commit; with `autocommit = false`, it still leaves its changes uncommitted.

## Plan

Inspect the existing setup refresh and init paths, add workflow tests demonstrating both failures and the no-op and disabled-autocommit cases, then reuse the setup lock and dirty-file guard for config-driven init commits. Run formatting and checks, commit, and hand off for review.

## Notes

Before the fix, both new bug tests failed: init left AGENTS.md dirty and accepted dirty setup files. Both pass after the change.

Reviewed: make check passed (1423 tests).
1: pass - test_init_autocommits_restored_guide passes; with branch tests on merge base and PYTHONPATH set to its src, pytest fails with M AGENTS.md instead of a clean status.
2: pass - test_init_refuses_dirty_setup_without_writing passes; the same merge-base pytest run fails because init exits 0 instead of refusing.
3: pass - make check passes test_init_no_change_makes_no_commit and test_init_without_autocommit_leaves_changes.

## Summary

Init now commits setup upgrades when autocommit is enabled, under the main checkout lock and only when setup files are clean. Added workflow coverage and updated fixtures for the new commit behavior. make check passes.

## History

- 2026-11-28T13:02:08Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T21:19:48Z mellow-pearl-adder backlog → planning
- 2026-11-28T21:20:18Z mellow-pearl-adder: replaced notes; changed title, labels, description
- 2026-11-28T21:20:20Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:20:20Z mellow-pearl-adder planning → cold-read
- 2026-11-28T21:22:39Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:22:42Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T21:22:42Z mellow-pearl-adder planning → todo
- 2026-11-28T21:54:03Z quick-ebony-ibis todo → doing
- 2026-11-28T21:56:08Z quick-ebony-ibis: wrote the plan
- 2026-11-28T21:57:05Z quick-ebony-ibis: changed notes
- 2026-11-28T22:07:50Z quick-ebony-ibis: changed summary
- 2026-11-28T22:09:56Z quick-ebony-ibis doing → review
- 2026-11-28T22:15:13Z kind-ochre-quail: changed notes; ticked acceptance criteria
- 2026-11-28T22:15:13Z kind-ochre-quail review → done
