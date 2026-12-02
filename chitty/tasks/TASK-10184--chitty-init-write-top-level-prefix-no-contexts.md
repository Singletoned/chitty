---
title: "`chitty init`: write top-level `prefix`, no contexts"
status: done
labels:
  - epic:TASK-262
  - needs-minor
depends_on:
  - TASK-267
created: 2026-12-01
moved_from: TASK-NJJAA4
---

## Description

- Part of removing contexts (`TASK-262`). `TASK-267` adds the top-level `prefix` and `old_prefixes` settings and makes `default_context` and `[contexts.*]` optional.
- `chitty init` on an existing repository: when top-level `prefix` is missing, add it, copied from `[contexts.<default_context>]`, plus `old_prefixes` if that context has any. Do this for every workflow: not through `_add_missing_settings` in `src/chitty/store.py`, which skips most keys on `tickets` workflow configs. Leave `default_context` and every `[contexts.*]` table as they are. The pure function is `upgrade_config` in `src/chitty/store.py`.
- `chitty init` stops adding contexts: remove `_add_missing_backlog_context` and `_add_missing_human_review` from `src/chitty/store.py`. A new repository's `INITIAL_CONFIG` has `prefix = "TASK"` and no `default_context` or `[contexts]` tables, and `init_repo` creates only `chitty/tasks/`.
- Extend `valid_configs()` in `tests/config_strategies.py` so it also draws a default context other than `tasks`, `old_prefixes` on it, an inline-table `contexts`, and configs that already have a top-level `prefix`.
- Tests to change: delete `TestInitAddsBacklogContext` in `tests/test_backlog_context.py` and the `review = false` assertions on `[contexts.human]` in `tests/test_init_workflow.py`; move the anchors in `tests/test_run_model_defaults.py` that look for `[contexts.tasks]` in `INITIAL_CONFIG`. Update `docs/plan/config.md`.
- Out of scope: removing old `[contexts]` tables or their directories (decided later), and other `chitty init` upgrades.

## Acceptance Criteria

- [ ] New property test `tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_moves_prefix_to_top_level` (Hypothesis, `valid_configs()` extended as described): for every generated config, the upgraded text loads with the same prefix and old prefixes as before, has a top-level `prefix`, adds no `[contexts.*]` table or key, and upgrading again changes nothing. It fails today.
- [ ] New test `tests/test_init_top_level_prefix.py::TestInitWritesPrefix` (a `RepoTestCase`, because `chitty init` registers the project in the inbox): `chitty init` in an empty Git repository writes `chitty.toml` with `prefix = "TASK"` and without `default_context` or `contexts`, and creates `chitty/tasks/` but not `chitty/human/` or `chitty/backlog/`. It fails today.
- [ ] Regression tests: `tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_keeps_old_config` and `make check`.

## Plan

Extend generated configurations and add failing upgrade and empty-repository init tests; copy the effective default context prefix into existing configurations, simplify new setup, update affected tests and config documentation, then format and run checks.

## Notes

### 2026-12-02T03:50:16Z quick-khaki-newt

Before the fix, the upgrade property failed on the missing prefix and unwanted context changes; the empty-repository init test failed on the missing top-level prefix.

### 2026-12-02T04:05:28Z sunny-bronze-badger

Reviewed: Prefix upgrade and fresh repository setup meet the criteria.
1: pass - The property test passes in `make check`; applying its test changes to the merge base and running it with that checkout on `PYTHONPATH` fails with `KeyError: 'prefix'` and unwanted context changes.
2: pass - The fresh-init test passes in `make check`; the same test on the merge base fails with `KeyError: 'prefix'`.
3: pass - `make check` passes, including `test_upgrade_keeps_old_config` (1562 passed, 859 subtests passed).

## Summary

New repositories use a top-level TASK prefix and create only the tasks directory. Existing configurations gain the effective default prefix and old prefixes without changing contexts. Property and CLI tests cover upgrades and fresh init; make check passes.

## History

- 2026-12-01T22:07:30Z plan-loop → planning
- 2026-12-01T22:07:53Z plan-loop planning → cold-read
- 2026-12-01T22:09:53Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:13:13Z plan-loop: changed description
- 2026-12-01T22:13:30Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-NJJAA4
- 2026-12-01T22:25:50Z human: changed owner
- 2026-12-01T22:25:50Z human to-approve → todo
- 2026-12-02T03:47:07Z quick-khaki-newt todo → doing
- 2026-12-02T03:49:34Z quick-khaki-newt: wrote the plan
- 2026-12-02T03:50:16Z quick-khaki-newt: changed notes
- 2026-12-02T03:57:41Z quick-khaki-newt: changed summary
- 2026-12-02T03:59:42Z quick-khaki-newt doing → review
- 2026-12-02T04:05:28Z sunny-bronze-badger: changed notes
- 2026-12-02T04:05:28Z sunny-bronze-badger review → done
