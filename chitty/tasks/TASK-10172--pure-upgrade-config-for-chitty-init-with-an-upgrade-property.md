---
title: Pure `upgrade_config` for `chitty init`, with an upgrade property
status: done
priority: first
created: 2026-12-01
moved_from: TASK-PVKFYS
---

## Description

`init_repo` in `src/chitty/store.py` upgrades an existing config's text in steps spread through the function, mixed with Git, ticket-file migration and the managed guide. In order: `_add_missing_settings`; `add_runner_workflow` when the recorded `chitty_version` is absent or differs from `CHITTY_VERSION`; `_add_missing_agent_commands_table` when the workflow is `runner`; `_add_missing_human_review`; `_add_missing_backlog_context`; the `chitty_version` rewrite. No test checks that an upgrade keeps the old config. Move these steps, in the same order and with the same conditions, into one pure function. `TASK-414` will add its layout step to it.

Add `upgrade_config(text: str, pyproject: bool, project: str, config: RepoConfig) -> str` in `src/chitty/store.py`. `project` is the default project name `init_repo` derives; `config` is what `load_repo_config` returns for the repository. Steps that read raw keys (`settings`) get them by parsing `text` with `tomllib`, as today, not from `config`, which fills defaults. `init_repo` calls it where the steps are today. `_set_autocommit` stays in `init_repo`: it changes a value on request and is not part of the upgrade.

Fix two bugs the property finds:

- The `chitty_version` rewrite misses a line with leading spaces or a trailing comment, so the old version stays. Match the forms `add_runner_workflow` matches, keeping any trailing comment.
- `_add_missing_settings` inserts with no newline before it when the section runs to the end of a text with no final newline, producing invalid TOML.

Add a Hypothesis strategy `valid_configs()` in a new `tests/config_strategies.py`, beside `tests/ticket_strategies.py`, drawing `(text, pyproject)`. The text is a `chitty.toml` or a `pyproject.toml` with other tables around `[tool.chitty]`. It holds any subset of the optional top-level settings with valid values, in any order, some lines indented or with trailing comments, the text ending with or without a newline; `chitty_version` absent or not newer than `CHITTY_VERSION`; `workflow` absent, `tickets` or `runner`; contexts with or without `human` and `backlog`; `[agent_commands]` present or absent. It never draws a `[tool.chitty]` header with a trailing comment, which crashes `init` today (`TASK-10173`). `TASK-414` reuses the strategy.

The test writes each text into a `RepoTestCase` repository, which isolates the machine-wide config, and gets `config` from `load_repo_config`.

Out of scope: changing what the upgrade adds or where; the layout (`TASK-414`).

Regression tests: the existing upgrade tests in `tests/test_init_workflow.py` and `tests/test_run_model_defaults.py` pass unchanged.

## Acceptance Criteria

- [x] Property test `tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_keeps_old_config` (Hypothesis, inputs from `valid_configs()`): written back to the repository, the result of `upgrade_config` loads with `load_repo_config`; every key and value in the old data (`tomllib`, nested tables included) is in the new data unchanged, except `chitty_version`, which equals `CHITTY_VERSION`; and calling `upgrade_config` on the result changes nothing. It fails before the two bug fixes, with `@example` cases for a trailing-comment `chitty_version` line and a text with no final newline.

## Plan

Extract the existing text upgrade steps into a pure function, preserving migration ordering and conditions. Add reusable valid TOML strategies and an upgrade preservation/idempotence property with explicit bug examples; demonstrate failures before fixing newline insertion and version rewriting, then run formatting and checks.

## Notes

### 2026-12-01T16:47:37Z rosy-teal-kestrel

The new property failed before fixes on both explicit examples: the commented version stayed 0.4.2, and missing final newline produced invalid TOML.

### 2026-12-01T17:00:27Z open-teal-raven

Reviewed: upgrade extraction and preservation property verified.
1: pass - make check: 1497 passed, including unchanged regression tests. In a temporary worktree, reverting both fixes and running python -m pytest tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_keeps_old_config -q produced two explicit-example failures: version 0.4.2 instead of 0.10.0, and invalid TOML after the missing newline. The property passes with the fixes.

## Summary

Extracted pure config upgrades and added reusable Hypothesis coverage for preservation and idempotence. Fixed commented or indented version rewrites and missing final newlines. Both explicit examples failed before fixes; make check passes.

## History

- 2026-12-01T16:23:19Z plan-loop → planning
- 2026-12-01T16:23:36Z plan-loop planning → cold-read
- 2026-12-01T16:25:31Z plan-loop cold-read → planning
- 2026-12-01T16:25:33Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:25:33Z plan-loop planning → to-approve
- 2026-12-01T16:25:46Z plan-loop: renumbered from TASK-PVKFYS
- 2026-12-01T16:36:32Z human: changed owner
- 2026-12-01T16:36:32Z human to-approve → todo
- 2026-12-01T16:44:21Z rosy-teal-kestrel todo → doing
- 2026-12-01T16:46:42Z rosy-teal-kestrel: wrote the plan
- 2026-12-01T16:47:37Z rosy-teal-kestrel: changed notes
- 2026-12-01T16:52:26Z rosy-teal-kestrel: changed summary
- 2026-12-01T16:54:29Z rosy-teal-kestrel doing → review
- 2026-12-01T17:00:27Z open-teal-raven: changed notes; ticked acceptance criteria
- 2026-12-01T17:00:27Z open-teal-raven review → done
