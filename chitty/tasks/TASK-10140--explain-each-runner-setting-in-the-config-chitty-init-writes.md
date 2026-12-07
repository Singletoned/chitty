---
title: Explain each runner setting in the config `chitty init` writes
status: done
labels:
  - untestable
depends_on:
  - TASK-10138
created: 2026-11-28
moved_from: TASK-VPJF3W
---

## Description

Decided with the person, 2026-11-28: a person switching a project to the runner needs to know which settings to fill in and what values are sensible. In sump an agent had to copy them from another project's `chitty.toml`.

Change the commented runner lines in `INITIAL_CONFIG` (`src/chitty/config.py`), and the same lines `chitty init` adds on upgrade (`_add_missing_settings` in `src/chitty/store.py`), so that each line says what the setting does and gives a typical value:

- `setup` and `check`: the project's install and check commands (for example `make install`, `make check`); needed for the runner.
- `agent_command`: the command that starts one agent session, with `{prompt}`; typical values for Pi and Claude Code, and that it can come from `~/.config/chitty/config.toml` (the machine-wide defaults ticket).
- `work_model`, `review_model`, `rebase_model`: used only when the command names no model; give the form `provider/model`.
- `[agent_commands]`: named alternatives chosen with `chitty run --agent <name>`.

One line above the block says the runner needs `workflow = "runner"` and that `chitty init` must be re-run after changing it. Keep each comment to one line. Update the expected-config fixtures and tests that compare `chitty init` output byte for byte.

## Plan

Update INITIAL_CONFIG in src/chitty/config.py and \_add_missing_settings/\_add_missing_agent_commands_table in src/chitty/store.py with one-line explanations and typical values for each runner setting, plus the workflow = runner header line. Update tests comparing init output.

## Notes

### 2026-12-04T09:58:02Z jolly-ginger-quail

Reviewed: runner comments shared through `RUNNER_SETTING_LINES` in `config.py`, used by `INITIAL_CONFIG` and `_add_missing_settings`.
1: pass - `chitty init` in a fresh temp repo writes `setup`/`check` lines naming install/check commands with `make install`/`make check`, needed for the runner.
2: pass - `agent_command` line gives `pi -p {prompt}`, `claude -p {prompt}` and `~/.config/chitty/config.toml`.
3: pass - model lines say they are used only when the command names no model, value `provider/model`.
4: pass - `[agent_commands] # named alternatives chosen with chitty run --agent <name>`, also on upgrade (`_add_missing_agent_commands_table`).
5: pass - header line about `workflow = "runner"` and re-running `chitty init`; each comment is one line.
6: pass - `make check` clean; `pytest tests/test_cli.py tests/test_config_layout.py tests/test_init_workflow.py tests/test_run_model_defaults.py`: 167 passed. The shuffle test now keeps free comment lines attached to the following setting, which is sensible.

## Summary

Shared commented runner setting lines between INITIAL_CONFIG in src/chitty/config.py and \_add_missing_settings/\_add_missing_agent_commands_table in src/chitty/store.py, adding one-line explanations, typical values, and the workflow = runner header line. Updated init, model-defaults, and config-layout tests.

## History

- 2026-11-28T21:20:38Z mellow-pearl-adder → todo
- 2026-11-28T21:20:40Z mellow-pearl-adder: changed dependencies
- 2026-11-28T21:20:51Z mellow-pearl-adder: changed description
- 2026-11-28T21:26:53Z mellow-pearl-adder: renumbered from TASK-VPJF3W
- 2026-12-03T23:02:15Z youthful-jade-puffin: wrote the plan
- 2026-12-03T23:02:15Z youthful-jade-puffin todo → doing
- 2026-12-03T23:17:18Z youthful-jade-puffin: changed summary
- 2026-12-03T23:17:18Z youthful-jade-puffin doing → review
- 2026-12-04T09:58:02Z jolly-ginger-quail: changed notes
- 2026-12-04T09:58:02Z jolly-ginger-quail review → done
- 2026-12-07T21:37:28Z plucky-ebony-falcon: changed owner
