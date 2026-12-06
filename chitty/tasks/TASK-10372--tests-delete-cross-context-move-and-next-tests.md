---
title: 'Tests: delete cross-context `move` and `next` tests'
status: done
labels:
  - epic:TASK-262
difficulty: low
created: 2026-12-06
moved_from: TASK-KN3AWN
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10185`. After `TASK-10185`, a repository has one configured context, `tasks`, so moving a ticket into `human` (or any other context) and choosing between contexts in `chitty next` stop working. Delete the tests, or the cases and steps within them, that need this, so they pass before and after `TASK-10185`. `TASK-10183` later removes `chitty move` and its remaining tests. Only `tests/` changes.
- Tests to change:
  - `tests/test_store.py::test_move_rewrites_references`: delete.
  - `tests/test_cli.py`: delete `test_move`; drop the `("move", "1", "human")` case from `test_refuses_all_single_ticket_writes_from_another_worktree`.
  - `tests/test_mcp.py::test_same_json_as_cli`: drop the `move` step and anything after it that needs `HUMAN-1`.
  - `tests/test_autocommit.py::test_each_write_is_one_commit_of_its_own_paths`: drop the `move` step and its assertions.
  - `tests/test_no_git_installed.py::test_commands_match_with_and_without_git`: drop the `move` case.
  - `tests/test_failed_writes_restore.py::test_move_restores_files_and_index_after_autocommit_failure`, `tests/test_autocommit_requires_git.py::test_move_refused`, `tests/test_provisional_ids.py::test_move_provisional_off_main_then_promote_on_main` and `tests/test_next.py::test_tie_breaks_across_contexts_by_task_id`: delete.
- The temporary edit below is the configuration change of `TASK-10185`: `git diff 9b86e2a26^ 9b86e2a26 -- src/chitty/config.py | git apply` (commit `9b86e2a26` on branch `task-10185`; it applies to `main`). It makes `RepoConfig._resolve_prefixes` always load one context, `tasks`.
- Out of scope: other tests of `chitty move` that still pass with the temporary edit (such as `test_move_reports_the_moved_task_not_the_last_one_rewritten`), and any `src/` change.
- No property test: it only deletes tests of behaviour that is being removed.

## Acceptance Criteria

- [x] With the temporary edit applied, uncommitted, none of the tests the description names fails or errors (deleted ones no longer exist); without the test changes, the same edit makes each of them fail. Record both results in a note, then revert the edit.
- [x] Regression tests: `make test` passes on the committed branch, and `git diff --stat main...HEAD -- src` is empty.

## Plan

Apply the specified temporary configuration change and run the named tests to establish the baseline; remove only the listed cross-context tests and steps, rerun them with the temporary change, then revert it, format, check, commit and run the full suite.

## Notes

### 2026-12-06T11:39:02Z plucky-violet-adder

With the temporary configuration patch, the original named tests all failed or errored: 12 failures, 1 error (including move and archive subtests). After removing the specified cases, the four surviving tests passed with 11 subtests; the temporary patch was reverted. Decided: retain archive coverage using TASK-1 rather than HUMAN-1, because archive itself does not require a context move.

### 2026-12-06T11:49:14Z tidy-fawn-yellowhammer

Reviewed:
1: pass - In a temporary merge-base worktree, applied the specified config diff and ran the ten named pytest nodes with PYTHONPATH set to that worktree: 12 failed, 1 error. Applied the branch test diff and reran the four surviving nodes: 4 passed, 11 subtests passed. The temporary worktree and patch were removed; the worker recorded both results.
2: pass - `make test` passed (1762 tests, 765 subtests); `git diff --stat main...HEAD -- src` was empty.

## Summary

Removed the specified cross-context move and next tests and steps while retaining archive coverage on TASK-1. The temporary single-context patch reproduced all named failures before the change and the surviving tests passed with it; the patch was reverted. Committed 540c067cb; make check and make test pass, and the branch has no src changes.

## History

- 2026-12-06T00:38:21Z plan-loop → planning
- 2026-12-06T00:51:21Z plan-loop: changed acceptance criteria
- 2026-12-06T00:52:18Z plan-loop planning → cold-read
- 2026-12-06T00:59:53Z plan-loop: changed description
- 2026-12-06T01:00:46Z plan-loop cold-read → to-approve
- 2026-12-06T09:48:34Z witty-silver-jay: renumbered from TASK-KN3AWN
- 2026-12-06T11:18:00Z human: changed owner
- 2026-12-06T11:18:00Z human to-approve → todo
- 2026-12-06T11:35:41Z plucky-violet-adder todo → doing
- 2026-12-06T11:38:08Z plucky-violet-adder: wrote the plan
- 2026-12-06T11:39:02Z plucky-violet-adder: changed notes
- 2026-12-06T11:41:21Z plucky-violet-adder: changed summary
- 2026-12-06T11:43:21Z plucky-violet-adder: changed owner
- 2026-12-06T11:43:21Z plucky-violet-adder doing → review
- 2026-12-06T11:49:14Z tidy-fawn-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-06T11:49:14Z tidy-fawn-yellowhammer review → done
