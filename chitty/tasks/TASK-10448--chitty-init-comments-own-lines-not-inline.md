---
title: '`chitty init` comments: own lines, not inline'
status: done
created: 2026-12-09
moved_from: TASK-A55A5C
---

## Description

`chitty init` writes two settings with a comment after the value on the same line:

- `archive = "move" # or "delete"; retain completed files or delete them` (`INITIAL_CONFIG` and `TICKETS_CONFIG` in `src/chitty/config.py`)
- `[agent_commands] # named alternatives chosen with chitty run --agent <name>` (`INITIAL_CONFIG`, and `_add_missing_agent_commands_table` in `src/chitty/store.py`, which upgrades add, including `[tool.chitty.agent_commands]` in `pyproject.toml`)

TOML formatters disagree on the spacing before such a comment: `tombi format` (used by `taidy`) wants two spaces, `taplo fmt` wants one. Whichever the project uses, its `check` rewrites `chitty.toml` in every ticket worktree, so Chitty refuses `doing -> review` (dirty worktree) and the worker may not fix it. Both formatters leave whole-line comments alone (checked with tombi 1.12.0 and taplo).

Change: move each comment onto its own line. Write exactly:

```toml
# "move" keeps completed task files in the archive; "delete" removes them
archive = "move"
```

and

```toml
[agent_commands]
# named alternatives chosen with chitty run --agent <name>
```

`standard_layout` keeps a comment line with the setting below it, as long as the comment does not look like a commented-out setting (`# name = ...`); the archive comment above does not. Keep `AGENT_COMMANDS_COMMENT` as the single source of the table comment. Update `tests/test_cli.py::test_init`, which asserts the old lines and `"  #" not in config`.

Out of scope:

- Rewriting inline comments already in a project's `chitty.toml`. Upgrades keep existing lines verbatim, so once a project formats them they stay formatted.
- Commented-out settings such as `# setup = "make install" # ...`: the whole line is a comment, so formatters leave it alone.
- A way to land a formatting-only change to `chitty.toml` from a branch. Not needed once Chitty writes stable lines.

## Acceptance Criteria

- [x] New Hypothesis test `tests/test_init_workflow.py::test_generated_config_has_no_inline_comments`: for inputs drawn from `upgrade_cases()` with each workflow (`runner`, `tickets`), and for the fresh `INITIAL_CONFIG` and `TICKETS_CONFIG` texts, no line that `upgrade_config` (or the template) adds, other than a whole-line comment, contains `#`. Build the `RepoConfig` with `load_repo_config` on a temporary file, as `tests/test_config_upgrade.py` does. Fails today on the archive and `[agent_commands]` lines.
- [x] `tests/test_init_workflow.py::test_init_writes_tickets_config`, `tests/test_init_workflow.py::test_init_workflow_upgrade`, `tests/test_init_workflow.py::test_init_migration_is_stable` and `tests/test_cli.py::test_init` expect the own-line comments above, and a second `chitty init` still changes nothing.
- [x] Regression tests: `tests/test_init_workflow.py::test_init_workflow_new`, `tests/test_init_workflow.py::test_upgrade_adds_only_the_workflow_settings`.

## Plan

Add a property test covering fresh templates and upgrade additions for both workflows, verify it fails before the fix, then move generated comments to their specified own lines and update init expectations. Run formatting, checks and relevant tests before handoff.

## Notes

### 2026-12-10T04:04:11Z lively-amber-dormouse

Before the fix, the new property test failed on the generated inline agent_commands comment (pytest test_generated_config_has_no_inline_comments). The upgrade cases need required format, autocommit and prefix fields to load as RepoConfig; the test supplies these without changing the generated cases.

### 2026-12-10T04:22:23Z witty-white-gannet

Reviewed: Generated comments use the required separate lines; checks and the full test suite pass.
1: pass - test_generated_config_has_no_inline_comments passes in make test for both workflows; with branch tests applied to the merge base, uv run pytest reports failures on the inline agent_commands and archive comments.
2: pass - make test passes all four updated init tests, including repeat-init stability; running them with branch tests on the merge base produced six failures on the old comments.
3: pass - make test passes test_init_workflow_new and test_upgrade_adds_only_the_workflow_settings. make check also passes.

## Summary

Moved generated archive and agent command comments onto their own lines for fresh configs and upgrades. Added property coverage for both workflows and retained idempotence checks. make check and make test pass; the new property test failed on the old inline table comment before the fix.

## History

- 2026-12-09T21:08:23Z quick-white-gannet → backlog
- 2026-12-09T21:08:23Z quick-white-gannet: changed notes
- 2026-12-09T21:18:32Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-A55A5C
- 2026-12-09T21:20:57Z plan-loop: changed owner
- 2026-12-09T21:20:57Z plan-loop to-plan → planning
- 2026-12-09T21:24:47Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-09T21:24:57Z plan-loop planning → cold-read
- 2026-12-09T21:25:29Z plan-loop: cold read
- 2026-12-09T21:25:33Z plan-loop cold-read → planning
- 2026-12-09T21:25:42Z plan-loop: changed acceptance criteria
- 2026-12-09T21:25:46Z plan-loop planning → cold-read
- 2026-12-09T21:26:07Z plan-loop: cold read
- 2026-12-09T21:26:10Z plan-loop cold-read → planning
- 2026-12-09T21:26:14Z plan-loop planning → to-approve
- 2026-12-09T22:45:37Z human: changed owner
- 2026-12-09T22:45:37Z human to-approve → todo
- 2026-12-10T03:59:32Z lively-amber-dormouse todo → doing
- 2026-12-10T04:03:14Z lively-amber-dormouse: ran work with agent_command
- 2026-12-10T04:03:26Z lively-amber-dormouse: wrote the plan
- 2026-12-10T04:04:11Z lively-amber-dormouse: changed notes
- 2026-12-10T04:08:26Z lively-amber-dormouse: changed summary
- 2026-12-10T04:11:51Z lively-amber-dormouse: changed owner
- 2026-12-10T04:11:51Z lively-amber-dormouse doing → review
- 2026-12-10T04:16:20Z witty-white-gannet: ran review with agent_command
- 2026-12-10T04:22:23Z witty-white-gannet: changed notes; ticked acceptance criteria
- 2026-12-10T04:22:23Z witty-white-gannet review → done
