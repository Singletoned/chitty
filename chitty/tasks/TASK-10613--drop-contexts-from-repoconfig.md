---
title: Drop `contexts` from `RepoConfig`
status: done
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

## Plan

Add a deterministic valid legacy-context example to the existing property test, verify it fails against the pre-change implementation and passes on this branch, then run formatting and checks.

## Notes

### 2026-12-22T19:49:21Z mellow-quartz-yellowhammer

Before the fix, test_old_context_settings_do_not_warn[False] fails because the legacy prefix resolves to None; the updated property and top-level case passed.

### 2026-12-22T20:08:41Z able-teal-heron

Review failed (tests): the updated property test does not exercise the legacy-prefix change under the normal test profile.
1: fail - In a detached merge-base worktree, applied the branch's tests/test_config.py diff and ran `.venv/bin/pytest -q tests/test_config.py::test_top_level_prefix_resolution`: `1 passed in 14.66s` against the old implementation. Add a deterministic valid legacy-context example to this property test so it fails before the implementation and passes after it, while retaining the existing generated cases.
2: pass - Both parametrizations of test_old_context_settings_do_not_warn passed in `make check test`; they cover configs with and without a top-level prefix.
3: pass - The specified `git grep` found no matches; `make check test` passed (2371 tests, 791 subtests; ruff and pyright clean).

### 2026-12-22T20:22:16Z quick-teal-quail

The explicit legacy example fails against merge-base c9ea61892: config.prefix is None instead of A. It passes on this branch; make check test passes (2371 tests, 791 subtests).

### 2026-12-22T20:32:17Z brisk-navy-jay

Reviewed: the earlier tests finding is resolved.
1: pass - The property retains its generated cases and asserts the resolved prefix fields. Applying the test diff to merge base f65b1d9 and running pytest -q tests/test_config.py::test_top_level_prefix_resolution failed on the explicit legacy example: None != 'A'; the branch passes in make check test.
2: pass - Both legacy warning regression cases passed in make check test, with and without the top-level prefix.
3: pass - The specified git grep found no matches; make check test passed (2380 tests, 791 subtests; ruff and pyright clean).

## Summary

Resolved current and legacy prefixes directly on RepoConfig, removed unused context models, and retained legacy configuration compatibility. Added an explicit property-test example verified to fail before the fix. make check test passes.

## History

- 2026-12-21T22:53:02Z plan-loop → planning
- 2026-12-21T22:53:09Z plan-loop planning → cold-read
- 2026-12-21T22:53:32Z plan-loop: cold read
- 2026-12-21T22:53:34Z plan-loop cold-read → planning
- 2026-12-21T22:53:53Z plan-loop: changed acceptance criteria
- 2026-12-21T22:54:47Z plan-loop planning → to-approve
- 2026-12-21T22:54:50Z plan-loop: renumbered from TASK-Q7X9KF
- 2026-12-21T23:28:07Z human to-approve → todo
- 2026-12-22T19:45:32Z mellow-quartz-yellowhammer todo → doing
- 2026-12-22T19:48:44Z mellow-quartz-yellowhammer: ran work with agent_command
- 2026-12-22T19:48:53Z mellow-quartz-yellowhammer: wrote the plan
- 2026-12-22T19:49:21Z mellow-quartz-yellowhammer: changed notes
- 2026-12-22T19:53:13Z mellow-quartz-yellowhammer: changed summary
- 2026-12-22T19:56:12Z mellow-quartz-yellowhammer: changed owner
- 2026-12-22T19:56:12Z mellow-quartz-yellowhammer doing → review
- 2026-12-22T20:02:25Z able-teal-heron: ran review with agent_command
- 2026-12-22T20:08:41Z able-teal-heron: changed acceptance criteria, notes
- 2026-12-22T20:08:41Z able-teal-heron review → doing
- 2026-12-22T20:17:30Z quick-teal-quail: ran work with agent_command
- 2026-12-22T20:17:43Z quick-teal-quail: wrote the plan
- 2026-12-22T20:22:16Z quick-teal-quail: changed notes, summary
- 2026-12-22T20:25:15Z quick-teal-quail: changed owner
- 2026-12-22T20:25:15Z quick-teal-quail doing → review
- 2026-12-22T20:28:22Z brisk-navy-jay: ran review with agent_command
- 2026-12-22T20:32:17Z brisk-navy-jay: changed notes
- 2026-12-22T20:32:17Z brisk-navy-jay review → done
