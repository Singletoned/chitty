---
title: 'Tests: delete random-ID and context `review` tests'
status: done
labels:
  - epic:TASK-262
difficulty: low
depends_on:
  - TASK-10373
created: 2026-12-06
moved_from: TASK-CHNTY8
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10185`. After `TASK-10185`, a repository has one configured context, `tasks`, and every other `[contexts.*]` setting is ignored, including `random_ids` and a context's own `review`. Delete the tests, or the cases and steps within them, that need those settings, so they pass before and after `TASK-10185`. `TASK-10296` later removes the code. Only `tests/` changes.
- Tests to change:
  - `tests/test_backlog_context.py`: delete every test except `test_plain_add_in_a_linked_worktree_uses_default_context`, keeping the fixture and constants it or `tests/test_status_dropped.py` still use.
  - `tests/test_status_dropped.py`: delete `test_backlog_ticket_cannot_be_dropped`; drop the `backlog` case from `test_add_dropped_is_refused`.
  - `tests/test_provisional_ids.py::test_random_context_stays_numeric_off_main` and `tests/test_renumber.py::test_refuses_unique_ticket_in_random_id_context`: delete.
  - `tests/test_next_number_main.py::test_linked_worktree_refuses_sequential_allocation_but_random_works`: drop the `[contexts.random]` half and rename it `test_linked_worktree_refuses_sequential_allocation`.
  - `tests/test_cli.py`: delete `test_context_review_override_can_disable_the_repository_default` and `test_context_review_override_can_require_review`.
  - `tests/test_config.py`: delete `test_context_review_override_loads`; drop the `contexts.human.review` case from `test_rejections`.
  - `tests/test_config_workflow.py::test_review_default_and_overrides_under_each_workflow`: drop the `context_review` dimension; keep the workflow and repository `review` checks.
- The temporary edit below is the configuration change of `TASK-10185`: `git diff 9b86e2a26^ 9b86e2a26 -- src/chitty/config.py | git apply` (commit `9b86e2a26` on branch `task-10185`; it applies to `main`). It makes `RepoConfig._resolve_prefixes` always load one context, `tasks`.
- Out of scope: the `random_ids` line in `tests/test_provisional_preflight.py` (`TASK-10185` changes that file), other `test_rejections` cases, and any `src/` change.
- No property test: it only deletes tests of behaviour that is being removed.

## Acceptance Criteria

- [x] With the temporary edit applied, uncommitted, none of the tests the description names fails or errors, apart from the `test_rejections` cases `used by more than one`, `upper-case` and `not allowed`, which `TASK-10185` changes (deleted tests no longer exist, and `.venv/bin/pytest tests/test_backlog_context.py` passes). Without the test changes, the same edit makes each named test fail. Record both results in a note, then revert the edit.
- [x] Regression tests: `make test` passes on the committed branch, and `git diff --stat main...HEAD -- src` is empty.

## Plan

Apply the specified configuration patch and run the named tests to establish failures; remove only the obsolete test cases, repeat the patched checks, revert the patch, then format, check and run the full suite before committing and handing off.

## Notes

### 2026-12-06T13:15:08Z friendly-khaki-adder

With the specified temporary config patch before test changes, all named obsolete tests or cases failed: 28 failures, 12 passes and 49 passing subtests; the three expected unrelated rejection cases also failed. After test changes, the surviving named tests passed except those three expected rejection cases: 15 passes, 42 passing subtests and 3 failed subtests. Reverted the config patch.

### 2026-12-06T13:24:37Z youthful-amber-dormouse

Reviewed:
1: pass - With the specified config patch, pytest on the surviving named tests passed except the three explicitly allowed rejection subtests; config patch reverted. The worker recorded the pre-change failures and post-change results in the earlier note; the diff removes the specified obsolete cases.
2: pass - make test: 1749 passed, 750 subtests passed; git diff --stat main...HEAD -- src was empty.

## Summary

Removed tests for random IDs and per-context review while retaining sequential allocation, workflow and repository review coverage. The specified temporary configuration patch was tested before and after and reverted. make check and make test pass; no src changes.

## History

- 2026-12-06T00:51:00Z plan-loop → planning
- 2026-12-06T00:52:27Z plan-loop planning → cold-read
- 2026-12-06T00:59:45Z plan-loop: changed description, acceptance criteria
- 2026-12-06T01:00:58Z plan-loop cold-read → to-approve
- 2026-12-06T09:48:34Z witty-silver-jay: renumbered from TASK-CHNTY8
- 2026-12-06T11:18:18Z human: changed owner
- 2026-12-06T11:18:18Z human to-approve → todo
- 2026-12-06T12:20:06Z friendly-khaki-adder todo → doing
- 2026-12-06T13:00:01Z friendly-khaki-adder: wrote the plan
- 2026-12-06T13:15:08Z friendly-khaki-adder: changed notes
- 2026-12-06T13:17:15Z friendly-khaki-adder: changed summary
- 2026-12-06T13:19:11Z friendly-khaki-adder: changed owner
- 2026-12-06T13:19:11Z friendly-khaki-adder doing → review
- 2026-12-06T13:24:37Z youthful-amber-dormouse: changed notes; ticked acceptance criteria
- 2026-12-06T13:24:37Z youthful-amber-dormouse review → done
