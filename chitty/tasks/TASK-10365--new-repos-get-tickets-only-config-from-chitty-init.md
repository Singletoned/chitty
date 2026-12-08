---
title: New repos get tickets-only config from `chitty init`
status: done
labels:
  - epic:TASK-331
  - needs-minor
priority: high
depends_on:
  - TASK-331
created: 2026-12-05
moved_from: TASK-QRRYRG
---

## Description

A new repository should get a tickets-only config. Today `chitty init` writes `INITIAL_CONFIG` (`src/chitty/config.py`): it has no `workflow` line, so it resolves to `tickets`, but it still holds `review = true`, the commented runner settings and `[agent_commands]`, which do nothing under `tickets`.

`TASK-331` adds `chitty init --workflow`; with `--workflow runner` a new repository keeps getting `INITIAL_CONFIG` plus `workflow = "runner"`.

Decisions:

- Add a tickets template beside `INITIAL_CONFIG` in `src/chitty/config.py` and keep `INITIAL_CONFIG` as the runner template (`tests/test_run_model_defaults.py` reads it). `init_repo` in `src/chitty/store.py` writes the tickets template for a new repository with no `--workflow` or with `--workflow tickets`, with today's project and version values and today's `main_branch` line after `project` on a branch other than `main`:

  ```toml
  format = 1
  prefix = "TASK"
  project = "<project>"
  chitty_version = "<version>"
  workflow = "tickets"
  autocommit = false

  # autoformat = "taidy format" # run on every written task file

  archive = "move" # or "delete"; retain completed files or delete them
  ```

  The text ends with a newline after the `archive` line. Reuse the existing `main_branch` insertion in `init_repo`. It is already stable under `standard_layout`.

Fixed text, so no property test: examples only.

Tests:

- New `tests/test_init_workflow.py::test_init_writes_tickets_config`: in a fresh `git init -b main` directory with no `chitty.toml`, `init` writes exactly the template above, `AGENTS.md`'s block holds `managed_guide("tickets")`, and a second `init` leaves both files byte-for-byte unchanged.
- `tests/test_cli.py::test_init` asserts the runner config from a plain `init`: pass `--workflow runner` to the `init` runs that create a config (the first, and the one after `chitty.toml` is removed), and replace its `resolve_workflow` branch with the runner assertions.

- `tests/test_config_layout.py::test_init_restores_shuffled_fresh_config` splits the fresh config on `[`, which the tickets template lacks: pass `workflow="runner"` to its two `init_repo` calls so it keeps checking the runner template.

## Acceptance Criteria

- [ ] New test `tests/test_init_workflow.py::test_init_writes_tickets_config` passes and fails before the change
- [ ] `tests/test_cli.py::test_init` passes with `--workflow runner`, `tests/test_config_layout.py::test_init_restores_shuffled_fresh_config` passes with `workflow="runner"`, and `make check` passes

## Plan

Add an explicit tickets template and select it for new tickets workflows; retain the runner template and existing branch insertion. First add the exact-output idempotence test and confirm it fails, then update existing runner-specific tests and run formatting, checks and tests.

## Notes

### 2026-12-08T08:45:29Z daring-bronze-wren

Cleared a stale `owner:plan-loop` label. The approval on 2026-12-07 removed the `owner:` field, but the owner-label migration (TASK-10388), rebased on top of it, added the label back, so the runner held this ticket for `plan-loop`.

### 2026-12-08T08:49:02Z youthful-lilac-gannet

Before the fix, the new exact-config test failed for both default init and explicit tickets: runner settings remained in the output.

### 2026-12-08T08:59:45Z youthful-ebony-falcon

Reviewed:
1: pass - test_init_writes_tickets_config passes for both workflows; on the merge base with the test applied, pytest reports 2 failures because runner settings remain in the config.
2: pass - pytest passed test_init and test_init_restores_shuffled_fresh_config; make check passed.

## Summary

New repositories now receive the explicit tickets-only template by default or with --workflow tickets; runner init retains its existing template. Exact-output and idempotence tests failed before the change and pass afterward. make check and make test pass.

## History

- 2026-12-05T20:05:48Z plan-loop → cold-read
- 2026-12-05T20:08:15Z plan-loop: changed description, acceptance criteria
- 2026-12-05T20:08:28Z plan-loop cold-read → planning
- 2026-12-05T20:08:30Z plan-loop planning → to-approve
- 2026-12-05T23:38:31Z witty-fawn-gannet: renumbered from TASK-QRRYRG
- 2026-12-07T21:51:13Z human: changed owner
- 2026-12-07T21:51:13Z human to-approve → todo
- 2026-12-08T08:45:29Z daring-bronze-wren: changed owner, notes
- 2026-12-08T08:46:17Z youthful-lilac-gannet todo → doing
- 2026-12-08T08:48:37Z youthful-lilac-gannet: wrote the plan
- 2026-12-08T08:49:02Z youthful-lilac-gannet: changed notes
- 2026-12-08T08:53:43Z youthful-lilac-gannet: changed summary
- 2026-12-08T08:55:41Z youthful-lilac-gannet: changed owner
- 2026-12-08T08:55:41Z youthful-lilac-gannet doing → review
- 2026-12-08T08:59:45Z youthful-ebony-falcon: changed notes
- 2026-12-08T08:59:45Z youthful-ebony-falcon review → done
