---
title: Read machine-wide defaults for runner agent settings
status: done
labels:
  - needs-minor
created: 2026-11-28
moved_from: TASK-FX99H2
---

## Description

Decided with the person, 2026-11-28: one machine-wide file holds the runner settings that depend on the machine's agent tools, so a new project does not copy them from another `chitty.toml`. In sump, switching to the runner meant copying `agent_command`, the models and `[agent_commands]` by hand from another project.

Change, in `src/chitty/config.py`:

- New file `$XDG_CONFIG_HOME/chitty/config.toml` (default `~/.config/chitty/config.toml`), path found like `user_contexts_path()`. A new pydantic model `MachineConfig` with `extra="forbid"` (as `UserContexts` does) reads it, with optional `agent_command`, `work_model`, `review_model`, `rebase_model` (non-blank strings) and `agent_commands` (a table of non-blank names to non-blank commands). Unknown keys, blank values or invalid TOML raise `ChittyError` naming the file. It does not go through `_remove_unknown_configuration_keys`.
- `load_repo_config` fills the repository's raw settings before `RepoConfig` validation: each of the four settings the repository does not set comes from the file, and so does each `[agent_commands]` name the repository does not define. A repository value always wins; with no file, nothing changes.
- `chitty init` keeps writing and validating the repository's own text only, so machine values are never copied into a repository.
- `setup`, `check` and every other setting stay per repository only.

Document the file in `docs/plan/config.md` and the README.

## Acceptance Criteria

- [x] Property in a new `tests/test_property_user_config.py` (Hypothesis, `RepoTestCase`): for drawn repository and machine-wide values of the five settings, each set or unset, and drawn `[agent_commands]` names on each side, the loaded `RepoConfig` has the repository value where it sets one, else the machine-wide value, else today's default; `agent_commands` is the machine-wide table updated by the repository's. Each example rewrites or deletes both `chitty.toml` and the machine-wide file. Fails today.
- [x] Same file: a machine-wide file with an unknown key (for example `check = "x"`) or invalid TOML makes `chitty list` exit non-zero with an error naming the file.

## Plan

Validate a strictly scoped machine config separately, merge its explicitly set runner defaults into raw repository settings before repository validation, and keep init validation isolated. Add property and CLI error tests, then document precedence and location.

## Notes

Pre-fix property test failed: machine agent_command was ignored (repository unset, machine set). Initial CLI test used an unsupported --root option; correcting it to CHITTY_ROOT.

Reviewed: Machine-wide defaults and repository precedence are implemented and documented; make check passed (1448 tests).
1: pass - tests/test_property_user_config.py::TestMachineConfig::test_precedence passes; running it with the branch test on the merge base failed with None != '0' for a machine agent_command.
2: pass - tests/test_property_user_config.py::TestMachineConfig::test_invalid_machine_file_fails_cli passes; on the merge base both unknown-key and invalid-TOML cases failed because chitty list exited 0.

## Summary

Added strictly validated machine-wide runner defaults with repository precedence, property and CLI error tests, and documentation. Pre-fix property failed on ignored machine agent_command; make check passed.

## History

- 2026-11-28T21:20:00Z mellow-pearl-adder → cold-read
- 2026-11-28T21:20:02Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:22:15Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:22:17Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T21:22:19Z mellow-pearl-adder planning → todo
- 2026-11-28T21:26:53Z mellow-pearl-adder: renumbered from TASK-FX99H2
- 2026-11-29T00:34:50Z mellow-lilac-otter todo → doing
- 2026-11-29T00:36:57Z mellow-lilac-otter: wrote the plan
- 2026-11-29T00:37:32Z mellow-lilac-otter: changed notes
- 2026-11-29T00:40:01Z mellow-lilac-otter: changed summary
- 2026-11-29T00:41:53Z mellow-lilac-otter doing → review
- 2026-11-29T00:47:07Z able-silver-eel: changed notes; ticked acceptance criteria
- 2026-11-29T00:47:07Z able-silver-eel review → done
