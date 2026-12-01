---
title: Rewrite the config into its standard layout in `chitty init`
status: to-approve
labels:
  - needs-minor
priority: first
owner: plan-loop
created: 2026-11-19
---

## Description

On upgrade, `chitty init` (`init_repo` in `src/chitty/store.py`) appends missing settings before the first table (`_add_missing_settings`) and, when the recorded version changes, inserts `workflow` after `chitty_version` (`add_runner_workflow`). So upgraded configs drift from fresh ones. Instead, every `init` on an existing config puts its top-level settings in one standard order.

Add a pure function `standard_layout(text: str, pyproject: bool) -> str` in `src/chitty/store.py`. In `init_repo`, call it once on the upgraded text, after the existing additions and before the `updated != text` check. The caller has already checked the text is valid TOML.

The settings section runs from the start of `chitty.toml`, or from the line after `[tool.chitty]` in `pyproject.toml`, to the next table header: a line starting `[` where the section text before it parses with `tomllib`. Text after that header stays byte for byte, including all tables.

Order of known settings, one blank line between non-empty groups, none inside a group:

1. `format`, `default_context`, `project`, `main_branch`, `chitty_version`, `workflow`, `autocommit`, `review`
2. `autoformat`, `setup`, `check`, `landing_check`, `agent_command`, `cold_read_command`, `error_reporter`, `agent_timeout`, `command_timeout`
3. `work_model`, `review_model`, `rebase_model`
4. `archive`, `job_order`, `priorities`, `list_width`, `protected_paths`

Any other key (unknown, quoted or dotted) follows in a last group, in its original order. Keep the order as a module-level constant in `src/chitty/config.py`, and rewrite `INITIAL_CONFIG` in this layout so fresh and upgraded configs match.

How lines move:

- An entry is a key line plus the following lines up to the first point where the entry alone parses with `tomllib`. Lines inside an entry never move or change.
- A commented-out setting is a line matching `#`, optional spaces, a known key, optional spaces, `=`. It takes that key's place; several keep their order, and if the key is also set they go directly above it.
- Any other comment line moves with the next entry; comments after the last entry stay last.
- Blank lines between entries are dropped; the groups decide them. A non-empty section ends with exactly one blank line when a table follows; an empty section stays empty.

Out of scope: what `init` adds, the wording of commented lines (`TASK-10140`), tables, and the existing crash on a `[tool.chitty]` header with a trailing comment.

Update tests that assert where `init` places a line, and the stale comment in `tests/test_run_model_defaults.py::TestRunModelDefaults::test_init_adds_rebase_model_once_when_upgrading`.

## Acceptance Criteria

- [ ] Property test `tests/test_config_layout.py::TestStandardLayout::test_layout_keeps_values_and_comments` (Hypothesis): for a `chitty.toml` or `pyproject.toml` text whose settings section holds any subset of the known settings plus unknown keys, in any order, with comment lines, commented-out setting lines, blank lines and multi-line arrays mixed in, `standard_layout` gives text that `tomllib` parses to the same data, keeps every comment line the same number of times, lists known keys, read from key lines and commented-out setting lines together, in the layout order, leaves text before the section and from the next table header on unchanged, and is unchanged by a second call.
- [ ] Test `tests/test_config_layout.py::TestStandardLayout::test_init_restores_shuffled_fresh_config`: `standard_layout` leaves a fresh config from `init_repo` unchanged; with the non-blank lines of its settings section put in reverse order, a second `init_repo` restores it byte for byte.

## History

- 2026-11-19T10:01:39Z quick-ginger-lapwing → backlog
- 2026-11-30T21:38:22Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:02Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:22:14Z plan-loop: changed owner
- 2026-12-01T14:22:14Z plan-loop to-plan → planning
- 2026-12-01T14:23:35Z plan-loop: changed labels, description, acceptance criteria
- 2026-12-01T14:23:35Z plan-loop planning → cold-read
- 2026-12-01T14:24:52Z plan-loop cold-read → planning
- 2026-12-01T14:24:53Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:24:53Z plan-loop planning → cold-read
- 2026-12-01T14:25:00Z plan-loop cold-read → planning
- 2026-12-01T14:25:02Z plan-loop: changed acceptance criteria
- 2026-12-01T14:25:02Z plan-loop planning → cold-read
- 2026-12-01T14:26:24Z plan-loop cold-read → planning
- 2026-12-01T14:26:26Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:26:26Z plan-loop planning → to-approve
- 2026-12-01T14:26:33Z plan-loop to-approve → planning
- 2026-12-01T14:26:34Z plan-loop: changed description
- 2026-12-01T14:26:34Z plan-loop planning → to-approve
