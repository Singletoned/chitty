---
title: 'Tests: `HUMAN-` setups without the `human` context'
status: todo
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
