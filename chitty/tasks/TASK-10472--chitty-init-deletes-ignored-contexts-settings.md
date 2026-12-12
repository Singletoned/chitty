---
title: '`chitty init` deletes ignored `[contexts.*]` settings'
status: todo
labels:
  - needs-minor
priority: medium
created: 2026-12-11
moved_from: TASK-GRB9Y6
---

## Description

Since contexts were removed, every `[contexts.*]` key except the default context's `prefix`/`old_prefixes` (when there is no top-level `prefix`) is ignored, and whole-repository `chitty check` warns about them (`ignored_context_keys` in `src/chitty/config.py`). Each repository then needs a hand edit; this repository needed three rounds of check-and-delete on 2026-12-11. `chitty init` is the upgrade path and already rewrites the configuration, so it should delete them.

Change: in `upgrade_config` (`src/chitty/store.py`), after the top-level `prefix` is added, delete every key `ignored_context_keys` reports for the resulting settings, then every `[contexts.*]` table left empty, keeping comments and other tables unchanged. `chitty init` prints one line per deleted key, `removed contexts.human.review (ignored since contexts were removed)`, after its usual output. The removal is part of init's usual setup changes and commit policy. The check warning stays, for keys added by hand later. Update the existing upgrade properties in `tests/test_config_upgrade.py`, which assert that `contexts` and every old setting survive: they must instead assert that no ignored context key remains, the effective `prefix` and `old_prefixes` are unchanged, every other setting survives, and upgrading twice gives the same text.

## Acceptance Criteria

- [ ] `tests/test_config_upgrade.py::test_init_deletes_ignored_context_keys`: a configuration with top-level `prefix = "TASK"`, `[contexts.tasks]` with `prefix`, `[contexts.human]` with `prefix` and `review = false`, `[contexts.backlog]` with `prefix` and `random_ids = true`, and a following `[agent_commands]` table with a comment: after `chitty init`, no `[contexts.*]` table remains, `[agent_commands]` and its comment are unchanged, one `removed contexts.<table>.<key> ...` line is printed per deleted key, and whole-repository `chitty check` reports no ignored keys.
- [ ] `tests/test_config_upgrade.py::test_init_keeps_default_context_prefix`: a configuration with no top-level `prefix` whose default context sets `prefix = "NEW"` and `old_prefixes = ["OLD"]` gets top-level `prefix = "NEW"` and `old_prefixes = ["OLD"]` and loses the context table; existing tickets `NEW-1` and `OLD-1` still resolve.
- [ ] `tests/test_config_upgrade.py::test_upgrade_moves_prefix_to_top_level` and `tests/test_config_upgrade.py::test_upgrade_keeps_old_config` pass with the updated assertions described above.

## History

- 2026-12-11T23:47:24Z youthful-russet-wren → planning
- 2026-12-11T23:49:41Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:50:02Z youthful-russet-wren: cold read
- 2026-12-11T23:50:03Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:51:50Z youthful-russet-wren: changed description
- 2026-12-11T23:51:56Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:52:03Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:52:12Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:54:32Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:55:01Z youthful-russet-wren: cold read
- 2026-12-11T23:55:03Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:57:06Z youthful-russet-wren planning → todo
- 2026-12-12T00:02:21Z youthful-russet-wren: renumbered from TASK-GRB9Y6
