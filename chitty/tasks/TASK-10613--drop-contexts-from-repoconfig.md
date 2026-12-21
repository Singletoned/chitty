---
title: Drop `contexts` from `RepoConfig`
status: todo
depends_on:
  - TASK-10574
created: 2026-12-21
moved_from: TASK-Q7X9KF
---

## Description

Contexts were removed by "Remove contexts (parent)" (`TASK-262`), but `RepoConfig` in `src/chitty/config.py` still stores the ticket prefix as `contexts = {"tasks": ...}` with `default_context = "tasks"`, whatever the file says. Callers must write `config.contexts[config.default_context].prefix`, and `config.prefix` is `None` for old files.

Store the prefix once:

- `RepoConfig.prefix` (always a string) and `RepoConfig.old_prefixes` hold the values in use, whether they came from the top level or from an old `[contexts.*]` table. Callers use them.
- `RepoConfig.contexts`, `RepoConfig.default_context` and `ContextConfig` go.
- `UserContext`, `UserContexts` and `load_user_contexts` go, with their tests: only tests use them.

Which config files load, and with which prefixes, does not change. In particular:

- An old file with `default_context` and `[contexts.*]` but no `prefix` still loads. A missing or invalid prefix in it is still an error.
- `default_context` and `contexts` must not start to trigger the "ignoring unknown configuration key(s)" warning, which is worked out from the fields of `RepoConfig`.
- `chitty init` still upgrades old files to a top-level `prefix`.

Keep `ignored_context_keys`, `_remove_context_settings` and `init_removed_context_keys`, which handle old settings, and `user_contexts_path`, which finds the machine config and the old `contexts.toml`. Also keep `CONTEXT_NAME_RE` and `RESERVED_CONTEXT_NAMES`, which `src/chitty/land.py` uses to recognise old folders.

## Acceptance Criteria

- [ ] The existing Hypothesis property test `tests/test_config.py::test_top_level_prefix_resolution` checks `config.prefix` and `config.old_prefixes` instead of `config.contexts`. It accepts and refuses the same files as before.
- [ ] Regression tests: `tests/test_config.py::test_old_context_settings_do_not_warn` loads one file with a top-level `prefix` plus `default_context` and `[contexts.tasks]`, and one without the top-level `prefix`. Neither prints an "unknown configuration key" warning.
- [ ] `git grep -nP '\bContextConfig\b|\bUserContexts?\b|load_user_contexts|config\.(contexts|default_context)\b' -- src tests` finds nothing, and `make check test` passes.

## History

- 2026-12-21T22:53:02Z plan-loop → planning
- 2026-12-21T22:53:09Z plan-loop planning → cold-read
- 2026-12-21T22:53:32Z plan-loop: cold read
- 2026-12-21T22:53:34Z plan-loop cold-read → planning
- 2026-12-21T22:53:53Z plan-loop: changed acceptance criteria
- 2026-12-21T22:54:47Z plan-loop planning → to-approve
- 2026-12-21T22:54:50Z plan-loop: renumbered from TASK-Q7X9KF
- 2026-12-21T23:28:07Z human to-approve → todo
