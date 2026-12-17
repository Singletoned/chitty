---
title: 'Plan commands setup: document `[plan_commands]`'
status: todo
labels:
  - epic:plan-loop
depends_on:
  - TASK-10511
created: 2026-12-17
moved_from: TASK-PC8N9Z
---

## Description

A new repository has no way to learn how to set up `chitty run --mode plan` until it fails with `Missing plan_commands: start, resume`. `chitty init --workflow runner` writes no `[plan_commands]` table, and `chitty guide setup` (`src/chitty/roles/setup.md`) does not mention planning. This happened in project sump: an agent had to copy Chitty's own `chitty.toml` to find a working setup.

Change two things:

- `chitty init --workflow runner`, writing a new `chitty.toml`, ends with a commented `[plan_commands]` table: a short comment that `chitty run --mode plan` uses it, and commented `start`, `resume` and `join` lines using the same examples as `plan_commands_error` in `src/chitty/planning.py`. Uncommented, the table must load as valid `plan_commands`. The `tickets` template is unchanged: `chitty run` needs `workflow = "runner"`.
- `chitty guide setup` gains a short step on planning: `start` and `resume` are required and need `{session}` and `{prompt}`; `join` is optional, needs `{session}`, and is used by `chitty join`; sessions run in a plan worktree with nobody watching, so the command must let the agent write files and run commands without asking; planning also needs `cold_read_command` (`TASK-10511`, `TASK-10536`). This guide is read only during setup, so it may grow by a few lines.

Depends on `TASK-10511` only so the two tickets do not edit the same templates and tests at once.

Out of scope: adding the table to existing configs when `chitty init` upgrades them; changing the missing-setting error; `chitty run --help` text.

## Acceptance Criteria

- [ ] New test `tests/test_init_workflow.py::test_init_writes_commented_plan_commands`: after `chitty init --workflow runner` in a fresh repository, `chitty.toml` contains a commented `[plan_commands]` table; with the leading `# ` removed from that table's header and its `start`, `resume` and `join` lines, the config loads with `plan_commands` equal to the example in `plan_commands_error`. It fails today because no such table is written. No property test: one fixed template. Regression tests: the rest of `tests/test_init_workflow.py`, updated for the new template text.

## History

- 2026-12-17T20:20:52Z able-zinc-jay → backlog
- 2026-12-17T20:20:52Z able-zinc-jay: changed notes
- 2026-12-17T20:22:19Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-PC8N9Z
- 2026-12-17T20:30:38Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:18:24Z plan-loop: changed owner
- 2026-12-17T22:18:24Z plan-loop to-plan → planning
- 2026-12-17T22:19:14Z plan-loop: replaced notes; changed dependencies, description, acceptance criteria
- 2026-12-17T22:19:20Z plan-loop planning → cold-read
- 2026-12-17T22:19:45Z plan-loop: cold read
- 2026-12-17T22:19:47Z plan-loop cold-read → planning
- 2026-12-17T22:20:04Z plan-loop: changed description, acceptance criteria
- 2026-12-17T22:20:07Z plan-loop planning → cold-read
- 2026-12-17T22:20:29Z plan-loop: cold read
- 2026-12-17T22:20:31Z plan-loop cold-read → planning
- 2026-12-17T22:20:42Z plan-loop planning → to-approve
- 2026-12-17T22:20:54Z plan-loop: changed owner
- 2026-12-17T23:14:43Z human to-approve → todo
