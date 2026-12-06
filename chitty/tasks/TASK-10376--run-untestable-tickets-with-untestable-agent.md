---
title: Run untestable tickets with `untestable_agent`
status: done
labels:
  - epic:empty-queue
  - needs-minor
created: 2026-12-06
moved_from: TASK-GKH3HJ
---

## Description

`untestable` tickets (wording in guides, docs, prompts) are skipped by `chitty next` and `chitty run` unless `--owner untestable` is given (`selection_owner`, `skip_reason`, `ranked` and `empty_queue_summary` in `src/chitty/selection.py`). They pile up in `todo`: on 2026-12-06, 6 of 13 `todo` tickets were untestable. The person finds Pi/Codex weak at writing content, Claude middling, and `agy` (Antigravity CLI) best.

Add an optional `chitty.toml` setting `untestable_agent`: the name of an `[agent_commands]` entry. Check that the name exists in `load_repo_config` (`src/chitty/config.py`), after machine and repo `[agent_commands]` are merged.

When it is set:

- **Selection.** With no `--owner`, `untestable` tickets in `todo` or `doing` are no longer skipped, so `chitty next`, `chitty run` and `chitty run --loop` pick them in normal order, and the empty-queue summary stops counting them as `untestable`. `untestable` tickets in `review` stay skipped (the person reviews them on the `chitty serve` review page, TASK-10382). `selection.py` takes no config today: pass a flag in from the `store.py` callers. Leave `selection_owner` unchanged, so `--owner untestable` still selects them and the lock records the same owner as now.
- **Agent.** When `chitty run` runs an `untestable` ticket and no `--agent` is given, it uses the `untestable_agent` name as if passed with `--agent` (`run.py`, where `agent_command` or `agent_commands.get(agent)` is chosen). An explicit `--agent` wins. Other tickets are unaffected.

When it is unset, nothing changes. Document the setting in `docs/plan/config.md` and the routing in `docs/plan/pipeline-and-feedback.md`, where untestable tickets are described.

Out of scope: this repository's `chitty.toml` (ticket branches never edit it; after landing, the person adds an `agy` entry and sets `untestable_agent`).

## Acceptance Criteria

- [ ] A new test `tests/test_next.py::test_untestable_agent_makes_untestable_work_selectable` sets `untestable_agent` and checks that `chitty next` (no `--owner`) lists a `todo` ticket labelled `untestable`, and `chitty next --owner untestable` still lists it. Regression test: `tests/test_next.py::test_untestable_label_without_owner_is_not_selected` (setting unset) passes unchanged.
- [ ] A new test `tests/test_run_untestable_agent.py::test_run_uses_untestable_agent` checks that `chitty run` on an `untestable` `todo` ticket runs the `[agent_commands]` entry named by `untestable_agent`, not `agent_command`, and that `--agent X` runs `X` instead. Write the fake agent inline, following `tests/test_run_model_defaults.py`.
- [ ] A new test in `tests/test_config.py` checks that `load_repo_config` raises `ChittyError` naming the missing entry when `untestable_agent` names no `[agent_commands]` entry, and accepts a name defined only in the machine config.

## Plan

Validate the optional named agent after config merging; pass its availability into selection and route untestable work to it unless explicitly overridden. Add focused selection, configuration and runner tests, update the design documentation, and run formatting and checks.

## Notes

### 2026-12-06T14:21:02Z vivid-violet-zander

Decided: explicitly owned untestable tickets also use the configured agent for work, because selection already treats that owner as untestable.

### 2026-12-06T14:27:52Z sunny-bronze-stoat

Reviewed: Focused tests pass and make check passes. Applied the three new tests to a temporary merge-base worktree and ran pytest with PYTHONPATH pointing to its src; all three failed as expected.
1: pass - test_untestable_agent_makes_untestable_work_selectable and unchanged test_untestable_label_without_owner_is_not_selected pass; baseline new test fails with no next ticket, 1 untestable.
2: pass - test_run_uses_untestable_agent passes for configured and explicit agents; baseline fails with default instead of writer.
3: pass - test_untestable_agent_validates_merged_commands passes; baseline fails because ChittyError is not raised.

## Summary

Added validated untestable_agent configuration, automatic work selection and agent routing with explicit override; review remains human-led. Added CLI, runner and merged-config tests and updated design docs. make check and make test passed (1760 tests).

## History

- 2026-12-06T11:31:04Z calm-indigo-vole → planning
- 2026-12-06T11:31:24Z calm-indigo-vole: changed description
- 2026-12-06T11:31:56Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:34:26Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:34:26Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:35:10Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:36:02Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:36:02Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:36:54Z calm-indigo-vole planning → todo
- 2026-12-06T11:37:16Z calm-indigo-vole: renumbered from TASK-GKH3HJ
- 2026-12-06T12:11:23Z calm-indigo-vole: changed description
- 2026-12-06T14:14:53Z vivid-violet-zander todo → doing
- 2026-12-06T14:17:07Z vivid-violet-zander: wrote the plan
- 2026-12-06T14:21:02Z vivid-violet-zander: changed notes
- 2026-12-06T14:21:24Z vivid-violet-zander: changed summary
- 2026-12-06T14:23:29Z vivid-violet-zander: changed owner
- 2026-12-06T14:23:29Z vivid-violet-zander doing → review
- 2026-12-06T14:27:52Z sunny-bronze-stoat: changed notes
- 2026-12-06T14:27:52Z sunny-bronze-stoat review → done
