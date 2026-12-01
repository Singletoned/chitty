---
title: Crash on `[tool.chitty]` header with a comment in `init`
status: planning
labels:
  - bug
owner: plan-loop
depends_on:
  - TASK-10172
created: 2026-12-01
moved_from: TASK-TZR73D
---

## Description

`chitty init` crashes with `AssertionError` on a `pyproject.toml` whose `[tool.chitty]` header has a trailing comment, such as `[tool.chitty] # settings`, which is valid TOML that `load_repo_config` accepts. `_add_missing_settings` and `_set_autocommit` in `src/chitty/store.py` find the header with `^\[tool\.chitty\]\s*$` and assert a match; `add_runner_workflow` uses `[ \t]*$`, also with no comment. Found by a cold read while planning the upgrade property, 2026-12-01. Once that lands, add this header form to `valid_configs()` in `tests/config_strategies.py` and make all three accept it.

## History

- 2026-12-01T16:25:24Z plan-loop → backlog
- 2026-12-01T16:25:46Z plan-loop: renumbered from TASK-TZR73D
- 2026-12-01T16:39:57Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:45:57Z plan-loop: changed owner
- 2026-12-01T16:45:57Z plan-loop to-plan → planning
