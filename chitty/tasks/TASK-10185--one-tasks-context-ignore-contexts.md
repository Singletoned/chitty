---
title: "One `tasks` context: ignore `[contexts]`"
status: done
labels:
  - epic:TASK-262
  - needs-minor
difficulty: medium
depends_on:
  - TASK-267
  - TASK-10182
  - TASK-10181
  - TASK-280
  - TASK-10295
  - TASK-10371
  - TASK-10372
  - TASK-10373
created: 2026-12-01
moved_from: TASK-R744JF
---

## Description

- Part of removing contexts (`TASK-262`). The repository has one configured context, `tasks`, in `chitty/tasks/`, whatever `default_context` says. Its prefix and old prefixes are those `TASK-267` resolves: the top-level `prefix` and `old_prefixes` if `prefix` is set, else the ones in the `default_context` table. Everything else in `[contexts.*]` is ignored and not validated, including `random_ids`, per-context `review` and the other tables' prefixes.
- How: `RepoConfig._resolve_prefixes` in `src/chitty/config.py`, on both of its paths (with and without a top-level `prefix`), so the loaded config always has `default_context == "tasks"` and `contexts == {"tasks": {prefix, old_prefixes}}`. Dead `random_ids` and `review` code stays for `TASK-10296`.
- An earlier, abandoned attempt is commit `9b86e2a26` (no longer on a branch; read it with `git show 9b86e2a26`): it made that change, `tests/test_single_context.py` and the rewritten property for criteria 1–3. Start from `main`, reuse what still fits, and update the tests listed below.
- Errors kept: `old_prefixes` without a top-level `prefix`. With no top-level `prefix`, a missing `default_context`, one with no table, a bad or repeated prefix in its table, and `contexts` that is not a table. With `prefix` set, a bad or repeated `prefix` or `old_prefixes` entry; `default_context` and `contexts` are overwritten whatever they hold, so nothing in them is an error. Leave the unknown-key warnings as they are; `TASK-10296` stops them inside `[contexts.*]`.
- The test tickets this depends on remove the other tests that need extra contexts. Besides those, a trial of this change failed these tests; update their expected results to the single context:
  - `tests/test_config.py`: `test_loads`, `test_loads_pyproject_tool_table`, `test_context_prefixes_are_valid_and_unique`, `test_context_old_prefixes` and the `test_rejections` cases `used by more than one`, `upper-case` and `not allowed`, which now load.
  - `tests/test_provisional_preflight.py`: the renumber plan no longer writes `HUMAN-` files; drop the `random_ids` line.
  - `tests/test_cli.py`: `test_list` and `test_dynamic_completion_lists_contexts_and_active_ids_first` (the context list is now `tasks`), and `test_add_errors` (the message for a dependency on an unknown `HUMAN-` ticket).
  - Any other failure is a defect in the change.
- Keep `CONFIG` in `tests/support.py`. Never edit this repository's `chitty.toml`. `TASK-10370` updates the docs.

## Acceptance Criteria

- [x] New test `tests/test_single_context.py::test_one_tasks_context`: in a Git repository on `main` whose `chitty.toml` has `chitty_version` set to `CHITTY_VERSION`, `prefix = "WORK"`, `workflow = "runner"`, `autocommit = false`, `review = true`, `default_context = "backlog"`, a `[contexts.backlog]` table with only `random_ids = true`, and a `[contexts.other]` table with only `review = false`, `chitty add x -d y` creates `chitty/tasks/WORK-1--x.md` with status `todo`, and `chitty edit WORK-1 -s done` is refused with `setting status done requires -s review first`. It fails today (`contexts.other.prefix: Field required`).
- [x] New test `tests/test_single_context.py::test_backlog_ticket_leaves_backlog`: in the same repository, a file `chitty/backlog/BACKLOG-12345678--y.md` with status `backlog`, written by the test, is moved by `chitty edit BACKLOG-12345678 -s todo`: the file stays at the same path with status `todo`. It fails today.
- [x] Rewritten property `tests/test_config.py::test_top_level_prefix_resolution` (Hypothesis, keeping its generated `prefix`, `old_prefixes`, `default_context` and context tables): every config that should load has `default_context == "tasks"` and exactly one context, `tasks`, with the resolved prefix and old prefixes; every other config raises `ChittyError`, with validity as the description gives it. It fails today.
- [x] Regression tests: `tests/test_old_prefixes.py` and `tests/test_unconfigured_directories.py` pass unchanged, and `make test` passes.

## Plan

Reuse the earlier single-context tests and property, verify they fail, then resolve configuration to tasks and update the specified affected expectations. Run formatting, checks and the full test suite before handoff.

## Notes

### 2026-12-06T14:01:43Z jolly-pearl-badger

Before the fix, both new single-context tests and the rewritten prefix-resolution property failed; the CLI tests reported contexts.other.prefix missing.

### 2026-12-06T14:12:57Z witty-lilac-ibis

Reviewed: Single-context resolution and complete diff checked.
1: pass - test_one_tasks_context passes; on merge-base with branch tests and PYTHONPATH=src it fails with contexts.other.prefix: Field required.
2: pass - test_backlog_ticket_leaves_backlog passes; on merge-base with branch tests and PYTHONPATH=src it fails with contexts.other.prefix: Field required.
3: pass - test_top_level_prefix_resolution passes; on merge-base with branch tests and PYTHONPATH=src it fails on extra contexts, wrong default, and rejected valid config.
4: pass - make test: 1757 passed, 747 subtests passed; regression files unchanged. make check passes.

## Summary

Resolved repository configuration to the single tasks context using top-level or selected legacy prefixes; updated CLI and renumbering expectations. The three new or rewritten tests failed before the fix. make check and make test passed (1757 tests); unchanged old-prefix and unconfigured-directory regressions passed.

## History

- 2026-12-01T22:11:31Z plan-loop → planning
- 2026-12-01T22:11:46Z plan-loop: changed description
- 2026-12-01T22:12:02Z plan-loop planning → cold-read
- 2026-12-01T22:12:51Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:13:28Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-R744JF
- 2026-12-01T22:27:22Z human: changed owner
- 2026-12-01T22:27:22Z human to-approve → todo
- 2026-12-03T16:15:31Z mellow-indigo-raven todo → doing
- 2026-12-03T16:17:25Z mellow-indigo-raven: wrote the plan
- 2026-12-03T16:17:54Z mellow-indigo-raven: changed notes
- 2026-12-03T16:20:07Z mellow-indigo-raven: changed notes
- 2026-12-03T16:20:14Z mellow-indigo-raven: changed owner, notes
- 2026-12-03T16:20:14Z mellow-indigo-raven doing → to-plan
- 2026-12-03T19:34:28Z plan-loop: changed owner
- 2026-12-03T19:34:28Z plan-loop to-plan → planning
- 2026-12-03T19:47:45Z plan-loop: replaced notes; changed difficulty, dependencies, description, acceptance criteria; wrote the plan
- 2026-12-03T19:47:58Z plan-loop planning → cold-read
- 2026-12-03T19:48:12Z plan-loop: changed description
- 2026-12-03T19:49:19Z plan-loop: changed description
- 2026-12-03T19:49:29Z plan-loop: changed description
- 2026-12-03T19:50:03Z plan-loop: changed description
- 2026-12-03T19:50:03Z plan-loop cold-read → planning
- 2026-12-03T19:50:07Z plan-loop planning → cold-read
- 2026-12-03T19:50:11Z plan-loop cold-read → to-approve
- 2026-12-03T22:46:35Z human: changed owner
- 2026-12-03T22:46:35Z human to-approve → todo
- 2026-12-04T09:48:44Z kind-quartz-zander todo → doing
- 2026-12-04T09:50:38Z kind-quartz-zander: wrote the plan
- 2026-12-04T09:54:17Z kind-quartz-zander: changed owner, notes
- 2026-12-04T09:54:17Z kind-quartz-zander doing → to-plan
- 2026-12-06T00:02:32Z plan-loop: changed owner
- 2026-12-06T00:02:32Z plan-loop to-plan → planning
- 2026-12-06T00:52:02Z plan-loop: replaced notes; changed dependencies, description; wrote the plan
- 2026-12-06T00:52:31Z plan-loop planning → cold-read
- 2026-12-06T00:52:43Z plan-loop: changed description
- 2026-12-06T00:52:51Z plan-loop: changed description
- 2026-12-06T01:00:18Z plan-loop: changed dependencies, description
- 2026-12-06T01:01:05Z plan-loop cold-read → to-approve
- 2026-12-06T01:01:24Z plan-loop: changed description
- 2026-12-06T09:48:22Z human: changed owner
- 2026-12-06T09:48:22Z human to-approve → todo
- 2026-12-06T09:48:52Z witty-silver-jay: changed dependencies
- 2026-12-06T09:49:01Z witty-silver-jay: changed description
- 2026-12-06T10:52:23Z witty-silver-jay: changed description
- 2026-12-06T13:59:23Z jolly-pearl-badger todo → doing
- 2026-12-06T14:01:29Z jolly-pearl-badger: wrote the plan
- 2026-12-06T14:01:43Z jolly-pearl-badger: changed notes
- 2026-12-06T14:05:10Z jolly-pearl-badger: changed summary
- 2026-12-06T14:07:04Z jolly-pearl-badger: changed owner
- 2026-12-06T14:07:04Z jolly-pearl-badger doing → review
- 2026-12-06T14:12:57Z witty-lilac-ibis: changed notes; ticked acceptance criteria
- 2026-12-06T14:12:57Z witty-lilac-ibis review → done
