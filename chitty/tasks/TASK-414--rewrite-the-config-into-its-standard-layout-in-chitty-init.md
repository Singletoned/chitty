---
title: Rewrite the config into its standard layout in `chitty init`
status: done
labels:
  - needs-minor
priority: first
depends_on:
  - TASK-10172
created: 2026-11-19
---

## Description

On upgrade, `chitty init` (`upgrade_config` in `src/chitty/store.py`, from `TASK-10172`) appends missing settings before the first table (`_add_missing_settings`) and, when the recorded version changes, inserts `workflow` after `chitty_version` (`add_runner_workflow`). So upgraded configs drift from fresh ones. Instead, every `init` on an existing config puts its top-level settings in one standard order.

Add a pure function `standard_layout(text: str, pyproject: bool) -> str` in `src/chitty/store.py`. Call it as the last step of `upgrade_config`.

The settings section runs from the start of `chitty.toml`, or from the line after `[tool.chitty]` in `pyproject.toml`, to the next table header: a line starting `[` where the section text before it parses with `tomllib`. Text from that header on stays byte for byte.

Order of known settings, one blank line between non-empty groups, none inside a group:

1. `format`, `default_context`, `project`, `main_branch`, `chitty_version`, `workflow`, `autocommit`, `review`
2. `autoformat`, `setup`, `check`, `landing_check`, `agent_command`, `cold_read_command`, `error_reporter`, `agent_timeout`, `command_timeout`
3. `work_model`, `review_model`, `rebase_model`
4. `archive`, `job_order`, `priorities`, `list_width`, `protected_paths`

Other keys (unknown, quoted or dotted) follow last, in their original order. Keep the order as a module-level constant in `src/chitty/config.py`, and rewrite `INITIAL_CONFIG` in this layout so fresh and upgraded configs match.

How lines move:

- An entry is a key line plus the following lines up to the first point where the entry alone parses with `tomllib`. Lines inside an entry never move or change.
- A commented-out setting is a line matching `#`, optional spaces, a known key, optional spaces, `=`. It always takes that key's place, even after the last entry; several keep their order, and if the key is also set they go directly above it.
- Any other comment line moves with the next entry; other comments after the last entry stay last.
- Blank lines between entries are dropped; the groups decide them. A non-empty section ends with exactly one blank line when a table follows, and with one newline at the end of the file; an empty section stays empty.

Out of scope: what `init` adds, the wording of commented lines (`TASK-10140`), tables, and the existing crash on a `[tool.chitty]` header with a trailing comment.

Update tests that assert where `init` places a line, and the stale comment in `tests/test_run_model_defaults.py::TestRunModelDefaults::test_init_adds_rebase_model_once_when_upgrading`.

## Acceptance Criteria

- [x] Property test `tests/test_config_layout.py::TestStandardLayout::test_layout_keeps_config` (Hypothesis): inputs are `valid_configs()` from `tests/config_strategies.py` with comment lines, commented-out setting lines, unknown keys, blank lines and multi-line arrays mixed into the settings section. The result of `standard_layout`, written into a `RepoTestCase` repository, loads with `load_repo_config`, parses with `tomllib` to the same data, keeps every comment line the same number of times, lists known keys (from key lines and commented-out setting lines together) in the layout order, leaves text before the section and from the next table header on unchanged, and is unchanged by a second call.
- [x] Test `tests/test_config_layout.py::TestStandardLayout::test_init_restores_shuffled_fresh_config`: `standard_layout` leaves a fresh config from `init_repo` unchanged; with the non-blank lines of its settings section put in reverse order, a second `init_repo` restores it byte for byte.
- [x] Regression test `tests/test_config_upgrade.py::TestUpgradeConfig::test_upgrade_keeps_old_config` still passes with `standard_layout` as the last step of `upgrade_config`.

## Plan

Extend the layout property to cover CRLF inputs, demonstrate the failure, then recognize CRLF section headers and verify formatting and checks.

## Notes

### 2026-12-01T17:11:56Z golden-quartz-otter

Decided: the review-merge timeout fixture must insert its settings in standard order, because the runner upgrades configuration before landing and otherwise creates an unrelated main commit. The shuffled fresh-config test fails with the layout step disabled and passes with it enabled.

### 2026-12-01T17:24:17Z jolly-indigo-newt

Review failed (tests): The layout property does not exercise valid CRLF input, and `standard_layout` rejects a valid CRLF `[tool.chitty]` header. Extend the property inputs and fix the header recognition.
1: fail - `.venv/bin/python` calling `standard_layout('[tool.chitty]\r\nformat = 1\r\n[tool.other]\r\nx=1\r\n', True)` raises `AssertionError`, although `tomllib.loads` accepts the input. The required pure function must handle valid section headers, not only LF. The property passed with the implementation, and failed on a temporary worktree with `standard_layout` replaced by `return text` (`test_layout_keeps_config`: key order `[17, 0, 1, 6]` != `[0, 1, 6, 17]`).
2: pass - `make check` passed; in a temporary worktree replacing `standard_layout` with `return text`, `test_init_restores_shuffled_fresh_config` failed with a reordered config.
3: pass - `make check` passed all 1500 tests, including `test_upgrade_keeps_old_config`; `upgrade_config` calls `standard_layout` as its last step.

### 2026-12-01T17:28:04Z jolly-fawn-eel

The extended layout property failed before the fix on a CRLF pyproject header and passes afterward. Decided: CRLF section separators use CRLF -> preserve the input line-ending style, because layout should not introduce mixed line endings.

### 2026-12-01T17:37:54Z lively-fawn-lapwing

Reviewed: The layout and CRLF fix meet the criteria; the earlier CRLF failure is resolved.
1: pass - `make check` passed, including the layout property. In a temporary worktree, replacing `standard_layout` with `return text` made `test_layout_keeps_config` fail: key order `[17, 0, 1, 6]` != `[0, 1, 6, 17]`.
2: pass - `make check` passed; with the same temporary mutation, `test_init_restores_shuffled_fresh_config` failed on the reordered config.
3: pass - `make check` passed all 1500 tests, including `test_upgrade_keeps_old_config`; `upgrade_config` calls `standard_layout` last.

## Summary

Standardized fresh and upgraded config layouts, preserving entries, comments and surrounding tables. Added layout properties including CRLF and fresh-init regression coverage. The CRLF property failed before the fix; make check passed (1500 tests).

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
- 2026-12-01T16:23:29Z plan-loop to-approve → planning
- 2026-12-01T16:23:30Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-01T16:23:30Z plan-loop planning → cold-read
- 2026-12-01T16:25:34Z plan-loop cold-read → planning
- 2026-12-01T16:25:36Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:25:36Z plan-loop planning → to-approve
- 2026-12-01T16:25:42Z plan-loop to-approve → planning
- 2026-12-01T16:25:44Z plan-loop: changed description
- 2026-12-01T16:25:44Z plan-loop planning → to-approve
- 2026-12-01T16:36:45Z human: changed owner
- 2026-12-01T16:36:45Z human to-approve → todo
- 2026-12-01T17:03:28Z golden-quartz-otter todo → doing
- 2026-12-01T17:05:39Z golden-quartz-otter: wrote the plan
- 2026-12-01T17:11:56Z golden-quartz-otter: changed notes
- 2026-12-01T17:16:22Z golden-quartz-otter: changed summary
- 2026-12-01T17:18:21Z golden-quartz-otter doing → review
- 2026-12-01T17:24:17Z jolly-indigo-newt: changed acceptance criteria, notes
- 2026-12-01T17:24:17Z jolly-indigo-newt review → doing
- 2026-12-01T17:27:32Z jolly-fawn-eel: wrote the plan
- 2026-12-01T17:28:04Z jolly-fawn-eel: changed notes
- 2026-12-01T17:30:06Z jolly-fawn-eel: changed summary
- 2026-12-01T17:32:04Z jolly-fawn-eel doing → review
- 2026-12-01T17:37:54Z lively-fawn-lapwing: changed notes; ticked acceptance criteria
- 2026-12-01T17:37:54Z lively-fawn-lapwing review → done
