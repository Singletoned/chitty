---
title: 'Init crash: `[tool.chitty]` header with a comment'
status: done
labels:
  - bug
depends_on:
  - TASK-10172
created: 2026-12-01
moved_from: TASK-TZR73D
---

## Description

`chitty init` crashes with `AssertionError` on a `pyproject.toml` whose header is `[tool.chitty] # settings`. That is valid TOML and `load_repo_config` accepts it. Three functions in `src/chitty/store.py` find the header with their own regex, none allowing a comment: `_add_missing_settings` and `_set_autocommit` use `^\[tool\.chitty\]\s*$` and assert a match; `add_runner_workflow` uses `[ \t]*$` and returns the text unchanged.

Add one helper, `_chitty_section(text: str, pyproject: bool) -> tuple[int, int]`, giving the start and end of the Chitty settings: for `chitty.toml`, from 0 to the first table header; for `pyproject.toml`, from the end of the `[tool.chitty]` header line to the next table header. The header may end with spaces, tabs and a `#` comment. When `pyproject` is true and no such header exists, raise `ChittyError` saying `init` needs a `[tool.chitty]` table header (`load_repo_config` already refuses a config with no `[tool.chitty]`, so `init` cannot reach this today). Use it in all three functions in place of their own matching. Output for the header forms matched today must not change.

`TASK-10172` adds `upgrade_config` and the `valid_configs()` strategy in `tests/config_strategies.py`, which leaves out this header form. Make the strategy, for `pyproject.toml` texts only, sometimes write the header as `[tool.chitty]` followed by optional spaces and a `# ` comment.

Out of scope: other header forms (spaces inside the brackets, quoted keys, `chitty` written as dotted keys under `[tool]`); context table headers with comments, which `_add_missing_human_review` and `_add_missing_backlog_context` skip without crashing.

Regression tests: the rest of `tests/test_init_workflow.py` passes unchanged.

## Acceptance Criteria

- [x] Property test `tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_keeps_old_config` passes with `valid_configs()` drawing a `[tool.chitty]` header with a trailing comment for some `pyproject.toml` texts, plus an `@example` with `[tool.chitty] # settings`. That example fails with `AssertionError` before the fix.
- [x] New class `tests/test_init_workflow.py::TestCommentedChittyHeader` (a `RepoTestCase`), test `test_autocommit_with_commented_header`: a clean, committed repository with no `chitty.toml` and a `pyproject.toml` holding `tests/support.py` `CONFIG` under `[tool.chitty] # settings` (context tables as `[tool.chitty.contexts.<name>]`) with `autocommit = false`. `init_repo` with `enable_autocommit=True` succeeds and the file then loads with `autocommit = true`. It fails with `AssertionError` before the fix.

## Plan

Add regression examples and commented-header generation, confirm both requested tests fail, then centralize section boundaries and run formatting and checks.

## Notes

### 2026-12-01T20:32:25Z rosy-hazel-falcon

Decided: upgrade_config and standard_layout also locate the header -> update both, because the dependency added two more header matches and the requested property otherwise still crashes.

### 2026-12-01T20:32:41Z rosy-hazel-falcon

Before fix, both requested regression tests fail with AssertionError in \_add_missing_settings (pytest, 2 failed).

### 2026-12-01T20:35:27Z rosy-hazel-falcon

The expanded shared strategy exposed a literal header assumption in the layout property; updated that test to locate the end of the header line.

### 2026-12-01T20:45:15Z tidy-silver-falcon

Reviewed: Commented headers are handled consistently; make check passed (1518 tests).
1: pass - test_upgrade_keeps_old_config passes in make check; running it with the branch tests at the merge base failed with AssertionError in \_add_missing_settings on the explicit commented-header example. The strategy generates commented pyproject headers.
2: pass - test_autocommit_with_commented_header passes in make check; running it with the branch tests at the merge base failed with AssertionError in \_add_missing_settings. The remaining init workflow tests also pass unchanged.

## Summary

Centralized Chitty section detection, including commented pyproject headers, and updated configuration upgrade and layout regression coverage. Both requested regression tests failed before the fix; make check passes.

## History

- 2026-12-01T16:25:24Z plan-loop → backlog
- 2026-12-01T16:25:46Z plan-loop: renumbered from TASK-TZR73D
- 2026-12-01T16:39:57Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:45:57Z plan-loop: changed owner
- 2026-12-01T16:45:57Z plan-loop to-plan → planning
- 2026-12-01T16:46:46Z plan-loop: changed title, description
- 2026-12-01T16:46:54Z plan-loop: changed acceptance criteria
- 2026-12-01T16:46:54Z plan-loop planning → cold-read
- 2026-12-01T16:48:16Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:48:16Z plan-loop cold-read → planning
- 2026-12-01T16:48:23Z plan-loop planning → to-approve
- 2026-12-01T20:01:24Z human: changed owner
- 2026-12-01T20:01:24Z human to-approve → todo
- 2026-12-01T20:29:54Z rosy-hazel-falcon todo → doing
- 2026-12-01T20:32:14Z rosy-hazel-falcon: wrote the plan
- 2026-12-01T20:32:25Z rosy-hazel-falcon: changed notes
- 2026-12-01T20:32:41Z rosy-hazel-falcon: changed notes
- 2026-12-01T20:35:27Z rosy-hazel-falcon: changed notes
- 2026-12-01T20:37:37Z rosy-hazel-falcon: changed summary
- 2026-12-01T20:39:42Z rosy-hazel-falcon doing → review
- 2026-12-01T20:45:15Z tidy-silver-falcon: changed notes; ticked acceptance criteria
- 2026-12-01T20:45:15Z tidy-silver-falcon review → done
