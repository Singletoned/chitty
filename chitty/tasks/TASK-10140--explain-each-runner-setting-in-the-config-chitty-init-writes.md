---
title: Explain each runner setting in the config `chitty init` writes
status: todo
labels:
  - untestable
owner: untestable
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

## History

- 2026-11-28T21:20:38Z mellow-pearl-adder → todo
- 2026-11-28T21:20:40Z mellow-pearl-adder: changed dependencies
- 2026-11-28T21:20:51Z mellow-pearl-adder: changed description
- 2026-11-28T21:26:53Z mellow-pearl-adder: renumbered from TASK-VPJF3W
