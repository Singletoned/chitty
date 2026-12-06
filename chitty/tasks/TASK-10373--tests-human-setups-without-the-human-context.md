---
title: 'Tests: `HUMAN-` setups without the `human` context'
status: done
labels:
  - epic:TASK-262
difficulty: low
depends_on:
  - TASK-10372
created: 2026-12-06
moved_from: TASK-VX88SN
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10185`. After `TASK-10185`, a repository has one configured context, `tasks`, so `repo.context("human")` raises `no context 'human'`. Some tests use the `human` context only to set up a `HUMAN-` ticket. Change them to write the file with `ticket_file` from `tests/support.py`, so they pass before and after `TASK-10185`. Only `tests/` changes.
- Tests to change:
  - `tests/test_store.py`: remove the `human` field from `Store` and stop `open_store` calling `repo.context("human")` (the `store` fixture of `tests/test_store.py` and `tests/test_check.py`; it makes 44 tests error after `TASK-10185`). In `test_missing_directory_is_empty`, use `store.tasks`, whose directory the `repo` fixture does not create. In `test_add_checks_dependencies`, write `HUMAN-1` with `ticket_file`.
  - `tests/test_check.py`: in `test_reports_every_problem`, write the `Blocker` as a `HUMAN-` file. In `test_scoped_to_context_and_paths`, write the bad `HUMAN-` ticket with `ticket_file` and assert that `contexts=[store.tasks]` finds exactly one problem; keep the path checks.
  - `tests/test_check_blocked_dependencies.py::test_dependency_in_another_context_is_resolved_for_path_filter`: write the archived `HUMAN-` dependency with `ticket_file` in `chitty/human/archive/`.
- The temporary edit below is the configuration change of `TASK-10185`: `git diff 9b86e2a26^ 9b86e2a26 -- src/chitty/config.py | git apply` (commit `9b86e2a26` on branch `task-10185`; it applies to `main`). It makes `RepoConfig._resolve_prefixes` always load one context, `tasks`.
- Out of scope: `tests/test_config.py` and any `src/` change. The ticket it depends on deletes `test_move_rewrites_references`, the last other user of `store.human`.
- No property test: it only changes how existing tests set up data.

## Acceptance Criteria

- [ ] With the temporary edit applied, uncommitted, `.venv/bin/pytest tests/test_store.py tests/test_check.py tests/test_check_blocked_dependencies.py` passes; before the test changes it fails or errors in 44 or more tests. Record both results in a note, then revert the edit.
- [ ] `rg -n 'context\("human"\)|store\.human' tests --glob '!test_config.py'` prints nothing; it prints matches today.
- [ ] Regression tests: `make test` passes on the committed branch, and `git diff --stat main...HEAD -- src` is empty.

## Plan

Replace human-context test setup with direct ticket files, verify the prescribed temporary single-context patch fails before and passes after, then revert it and run the full suite.

## Notes

### 2026-12-06T12:08:33Z mellow-pearl-quail

Temporary single-context patch: before changes, 1 failed and 43 errors; after changes, 47 passed and 14 subtests passed. Reverted the patch. Decided: use a missing TASK-999 dependency and create HUMAN-1 before the first lookup, because an unconfigured missing HUMAN prefix has a different error and discovery is cached.

### 2026-12-06T12:18:09Z honest-zinc-kestrel

Reviewed: complete diff inspected; temporary configuration edit reverted.
1: pass - prescribed pytest with temporary patch: merge-base with PYTHONPATH set to its src had 1 failed, 3 passed, 43 errors; branch had 47 passed, 14 subtests passed.
2: pass - rg for human context and store.human outside test_config.py returned no matches.
3: pass - make test: 1762 passed, 765 subtests passed; git diff --stat main...HEAD -- src was empty.

## Summary

Replaced human-context test setup with direct HUMAN ticket files. Single-context patch: 44 failures/errors before, 47 tests passed after; patch reverted. make check and make test passed; no src changes.

## History

- 2026-12-06T00:37:31Z plan-loop → planning
- 2026-12-06T00:51:15Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-06T00:52:23Z plan-loop planning → cold-read
- 2026-12-06T01:00:00Z plan-loop: changed description
- 2026-12-06T01:00:34Z plan-loop: changed description
- 2026-12-06T01:00:52Z plan-loop cold-read → to-approve
- 2026-12-06T09:48:34Z witty-silver-jay: renumbered from TASK-VX88SN
- 2026-12-06T11:18:09Z human: changed owner
- 2026-12-06T11:18:09Z human to-approve → todo
- 2026-12-06T12:04:55Z mellow-pearl-quail todo → doing
- 2026-12-06T12:07:04Z mellow-pearl-quail: wrote the plan
- 2026-12-06T12:08:33Z mellow-pearl-quail: changed notes
- 2026-12-06T12:10:34Z mellow-pearl-quail: changed summary
- 2026-12-06T12:12:28Z mellow-pearl-quail: changed owner
- 2026-12-06T12:12:28Z mellow-pearl-quail doing → review
- 2026-12-06T12:18:09Z honest-zinc-kestrel: changed notes
- 2026-12-06T12:18:09Z honest-zinc-kestrel review → done
