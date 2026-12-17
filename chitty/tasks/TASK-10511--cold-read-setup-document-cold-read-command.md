---
title: 'Cold-read setup: document `cold_read_command`'
status: todo
priority: medium
created: 2026-12-16
moved_from: TASK-FQMN2J
---

## Description

A new repository has no way to learn about `cold_read_command` until `chitty cold-read` fails. `chitty init` writes no line for it, and `chitty guide setup` does not mention it. The planning guide tells planners to cold-read every ticket, in every workflow. The missing-setting error (`TASK-10205`) gives one example line, but it does not say what the reader needs: read-only tools, and a model the command must name itself.

Change two things:

- `chitty init`, writing a new `chitty.toml` (`workflow = "tickets"` or `"runner"`), includes a commented `cold_read_command` line with a `pi -p {prompt}` example and a short comment that `chitty cold-read` runs it. Uncommented, the line must load as a valid `cold_read_command`.
- `chitty guide setup` (`src/chitty/roles/setup.md`) gains a short step on `cold_read_command`: it must contain `{prompt}`; `chitty cold-read` runs it from the repository root with `CHITTY_READ_ONLY=1` set, which makes Chitty refuse writes but does not limit the agent's own tools; no `*_model` setting applies, so the command names its own model; and it should use a cheap model different from the planner's, with read-only tools. This guide is read only during setup, not every session, so it may grow by a few lines.

Out of scope: adding the line to existing configs when `chitty init` upgrades them (they still get the missing-setting error); a `chitty check` warning when the setting is unset (it would nag repositories that do not cold-read, and the error already says what to add); changing the error text.

## Acceptance Criteria

- [ ] New test `tests/test_init_workflow.py::test_init_writes_commented_cold_read_command`, run for both `chitty init` and `chitty init --workflow runner` in a fresh repository: the written `chitty.toml` has a commented `cold_read_command` line, and with its leading `#` removed the config loads with a `cold_read_command` containing `{prompt}`. It fails today because no such line is written. No property test: two fixed templates, both tested. Regression tests: the rest of `tests/test_init_workflow.py`.

## History

- 2026-12-16T20:55:02Z golden-white-urchin → backlog
- 2026-12-16T20:55:03Z golden-white-urchin: changed notes
- 2026-12-16T20:59:22Z golden-white-urchin: changed priority, notes
- 2026-12-16T20:59:22Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-FQMN2J
- 2026-12-17T11:31:42Z plan-loop: changed owner
- 2026-12-17T11:31:42Z plan-loop to-plan → planning
- 2026-12-17T11:34:40Z plan-loop: replaced notes; changed title, description
- 2026-12-17T11:34:47Z plan-loop: changed acceptance criteria
- 2026-12-17T11:34:50Z plan-loop planning → cold-read
- 2026-12-17T11:35:28Z plan-loop: cold read
- 2026-12-17T11:35:29Z plan-loop cold-read → planning
- 2026-12-17T11:35:36Z plan-loop: changed description
- 2026-12-17T11:35:51Z plan-loop planning → to-approve
- 2026-12-17T11:36:12Z plan-loop: changed owner
- 2026-12-17T17:33:07Z human to-approve → todo
