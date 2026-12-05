---
title: Add `chitty init --workflow` to choose the workflow
status: done
labels:
  - needs-minor
priority: high
depends_on:
  - TASK-330
  - TASK-279
  - TASK-416
  - TASK-651
created: 2026-11-14
---

## Description

`chitty init` should let a person choose the `workflow` setting (`tickets` or `runner`) with `--workflow`. Today switching means editing `workflow` by hand and re-running `init`.

What exists (checked against `main` on 2026-12-05): the upgrade branch of `init_repo` in `src/chitty/store.py` calls `upgrade_config(text, pyproject, project, config)`, which adds only the settings `config.workflow` uses (for `runner`: `# review = true`, the six commented `RUNNER_SETTING_LINES` and `[agent_commands]`; for `tickets`, none), then `add_runner_workflow`, then `standard_layout`. A new repository gets `INITIAL_CONFIG` from `src/chitty/config.py`, which has no `workflow` line.

Decisions:

- New pure function `set_workflow(text: str, workflow: str, pyproject: bool) -> str` in `src/chitty/store.py`, next to `add_runner_workflow`, finding the section with `_chitty_section` as it does. If the section has a line matching `^[ \t]*workflow[ \t]*=`, replace that whole line with `workflow = "<workflow>"`; otherwise insert that line directly after the `chitty_version` line, as `add_runner_workflow` does, raising the same `ChittyError` when there is none. Commented lines such as `# workflow = "tickets"` are left alone.
- `chitty init --workflow [tickets|runner]` (a `click.Choice`) in `src/chitty/cli.py`. `init_from_cli` and `init_repo` gain a keyword-only `workflow: str | None` with no default; `cli.py` passes the option, every other caller (the `Repo` setup upgrades in `store.py`, tests) passes `workflow=None`. Without the option nothing changes.
- `upgrade_config` gains a keyword-only `workflow: str` with no default, used instead of `config.workflow`; `init_repo` passes the option or `config.workflow`, and `tests/test_config_upgrade.py` passes `workflow=config.workflow`. Upgrade with the option: pass `set_workflow(text, ...)` into `upgrade_config`, but keep comparing the result with the on-disk `text`, so a switch that only changes the `workflow` line is still written.
- New repository with the option: `INITIAL_CONFIG` with `set_workflow` applied. (`TASK-QRRYRG` gives new repositories a tickets-only template later.)
- `AGENTS.md`: keep the early `_managed_agents` call in `init_repo` (damaged markers fail before any write), passing the option's value when given, else today's workflow.
- After `init --workflow runner`, if the loaded config's `review` is `false`, `cli.py` prints exactly `reviews stay off until review = true is set in <path>` to stdout, where `<path>` is `config_source(Path.cwd())` (`chitty.toml` or `pyproject.toml`). Nothing is printed without the option or with `tickets`.
- Docs: `README.md` mentions `chitty init --workflow`; `src/chitty/roles/setup.md` step 2 says to set the workflow with `chitty init --workflow runner` from the main checkout and drops `workflow = "runner"` from its example block; the `workflow` comment in `docs/plan/config.md` says `init --workflow` sets it.

Out of scope: removing runner settings when switching to `tickets`; the new-repository template (`TASK-QRRYRG`).

Tests, in `tests/test_init_workflow.py`:

- Property `test_set_workflow_changes_only_the_workflow_line`, Hypothesis (the repository's property tool), `@settings(max_examples=examples(50))`, reusing `config_cases()` (returns `(text, version, pyproject, version_index, workflow)`; `version_index` is the `chitty_version` line's index in the whole text, `workflow` the existing line's value or `None`) and drawing a target from `("tickets", "runner")`. Expected: with a `workflow` line, the input's lines with that one line inside the Chitty section replaced (the suffix tables have their own `workflow =` lines, which stay); otherwise with `workflow = "<target>"` inserted at `version_index + 1`. The result parses with `tomllib`, its Chitty section's `workflow` is the target, and applying `set_workflow` again changes nothing.
- CLI examples, each in a fresh `git init -b main` directory with no `chitty.toml`, using the `cli` fixture or `CliRunner`. Let `TICKETS` be `format = 1`, `prefix = "TASK"`, `project = "<project>"`, `chitty_version = "<CHITTY_VERSION>"`, `workflow = "tickets"`, `autocommit = false`, a blank line, then `archive = "move"`, one per line. (1) `init --workflow runner`: `chitty.toml` is the rendered `INITIAL_CONFIG` with `workflow = "runner"` after `chitty_version`; `AGENTS.md`'s block holds `managed_guide("runner")`. (2) write `TICKETS` as `chitty.toml` and commit it, then `init --workflow runner`: the result's non-blank lines, as a multiset, are `TICKETS`'s with `tickets` changed to `runner` plus `# review = true`, the six `RUNNER_SETTING_LINES` values (with a single-brace `{prompt}`) and `f"[agent_commands] {AGENT_COMMANDS_COMMENT}"`; no reviews line is printed; the block holds `managed_guide("runner")`; a second plain `init` changes neither file. (3) after (1), `init --workflow tickets`: only the `workflow` line changes, nothing about reviews is printed, and the block holds `managed_guide("tickets")`. (4) as (2), with `review = false` after the `workflow` line: stdout contains the reviews line and the config gains no `# review = true`.

Regression tests: `tests/test_init_workflow.py::test_init_migration_is_stable`, `tests/test_init_workflow.py::test_tickets_upgrade_from_version`.

Before implementing, add `set_workflow` raising `NotImplementedError` and the option doing nothing, and confirm the new tests fail; then implement and run `make check`.

## Acceptance Criteria

- [x] The `set_workflow` property `tests/test_init_workflow.py::test_set_workflow_changes_only_the_workflow_line` passes, and fails against the `NotImplementedError` stub
- [x] CLI examples (1) and (2) pass: a new repository with `--workflow runner` gets `INITIAL_CONFIG` plus `workflow = "runner"`, and switching a tickets config to `runner` adds only the documented lines and re-renders the managed block, with a repeat `init` changing nothing
- [x] CLI examples (3) and (4) pass: switching to `tickets` changes only the `workflow` line, and the reviews line is printed only for `review = false`; `make check` passes

## Plan

Add focused property and CLI tests against a stub, verify failures, then implement workflow selection through init and configuration upgrades, update documentation, and run formatting and checks.

## Notes

### 2026-12-05T23:31:46Z lively-teal-eel

Verified the new property fails with NotImplementedError and the new CLI test fails with the no-op option before implementation; both pass after the change. make check and make test pass.

### 2026-12-05T23:37:47Z witty-fawn-gannet

Reviewed: implementation and complete diff inspected.
1: pass - pytest tests/test_init_workflow.py passed; with set_workflow replaced by a NotImplementedError stub, the property failed with NotImplementedError.
2: pass - workflow new and upgrade tests passed; with the CLI option ignored, both failed on missing workflow changes.
3: pass - workflow tests and make check passed; ignoring only tickets made test_init_workflow_new fail on runner remaining, and suppressing the warning made test_init_workflow_upgrade[True] fail on missing output. Regression tests in test_init_workflow.py passed.

## Summary

Added init workflow selection, workflow-aware config upgrades and managed guides, review warning, documentation, and property and CLI coverage.

## History

- 2026-11-14T18:21:54Z friendly-ginger-adder → planning
- 2026-11-14T18:23:27Z friendly-ginger-adder: changed description, acceptance criteria
- 2026-11-14T18:25:42Z friendly-ginger-adder: changed dependencies
- 2026-11-14T18:30:19Z friendly-ginger-adder: changed description, acceptance criteria
- 2026-11-14T18:30:31Z friendly-ginger-adder: changed description, acceptance criteria
- 2026-11-14T19:22:00Z friendly-ginger-adder: changed description
- 2026-11-19T10:01:42Z quick-ginger-lapwing: changed priority, notes
- 2026-11-19T11:05:50Z quick-ginger-lapwing: changed dependencies, description, acceptance criteria, notes
- 2026-11-21T23:12:15Z lively-zinc-newt: changed description, acceptance criteria
- 2026-11-21T23:12:15Z lively-zinc-newt planning → cold-read
- 2026-11-21T23:16:09Z lively-zinc-newt: changed description
- 2026-11-21T23:16:09Z lively-zinc-newt cold-read → planning
- 2026-11-21T23:16:27Z lively-zinc-newt: changed labels, notes
- 2026-11-22T11:14:48Z friendly-jade-stoat: changed labels, description, acceptance criteria, notes
- 2026-11-22T11:14:48Z friendly-jade-stoat planning → cold-read
- 2026-11-22T11:15:57Z friendly-jade-stoat: changed description
- 2026-11-22T11:15:57Z friendly-jade-stoat cold-read → planning
- 2026-11-22T11:15:59Z friendly-jade-stoat planning → cold-read
- 2026-11-22T11:17:04Z friendly-jade-stoat: changed description
- 2026-11-22T11:17:04Z friendly-jade-stoat cold-read → planning
- 2026-11-22T11:17:05Z friendly-jade-stoat planning → todo
- 2026-11-22T14:12:17Z golden-amber-jay todo → doing
- 2026-11-22T14:14:40Z golden-amber-jay: changed owner, notes
- 2026-11-22T14:14:40Z golden-amber-jay doing → planning
- 2026-11-24T07:42:23Z sunny-hazel-gannet: changed dependencies, notes
- 2026-12-05T09:01:38Z human: changed owner, notes
- 2026-12-05T09:01:38Z human planning → to-plan
- 2026-12-05T20:00:39Z plan-loop: changed owner
- 2026-12-05T20:00:39Z plan-loop to-plan → planning
- 2026-12-05T20:05:06Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-05T20:05:06Z plan-loop planning → cold-read
- 2026-12-05T20:05:56Z plan-loop: changed title, description, acceptance criteria
- 2026-12-05T20:08:13Z plan-loop: changed description
- 2026-12-05T20:08:23Z plan-loop cold-read → planning
- 2026-12-05T20:08:26Z plan-loop planning → to-approve
- 2026-12-05T23:24:26Z human: changed owner
- 2026-12-05T23:24:26Z human to-approve → todo
- 2026-12-05T23:25:20Z lively-teal-eel todo → doing
- 2026-12-05T23:27:18Z lively-teal-eel: wrote the plan
- 2026-12-05T23:31:46Z lively-teal-eel: changed notes, summary
- 2026-12-05T23:33:38Z lively-teal-eel: changed owner
- 2026-12-05T23:33:38Z lively-teal-eel doing → review
- 2026-12-05T23:37:47Z witty-fawn-gannet: changed notes; ticked acceptance criteria
- 2026-12-05T23:37:47Z witty-fawn-gannet review → done
