---
title: Remove the hand-started cold-read route
status: todo
labels:
  - epic:cold-read-route
depends_on:
  - TASK-10367
created: 2026-12-05
moved_from: TASK-PQ8AB7
---

## Description

The person decided (planning `TASK-10214`) that `chitty cold-read <ID>` is the only way to start a cold reader, so every read runs through the configured `cold_read_command`. Today the planning guide, the missing-setting error and this repository's docs still offer a hand-started reader. Remove that route:

- `src/chitty/roles/plan.md`: the bullet "Run `chitty cold-read <ID> "<doubts>"` if `cold_read_command` is set; else start a fresh cheap-model reader with `chitty guide cold-read <ID>` and your doubts." becomes "Run `chitty cold-read <ID> "<doubts>"`."
- `cold_read` in `src/chitty/run.py`: when `cold_read_command` is missing, the error keeps the `chitty.toml` setup example and drops the "Or put the ticket in cold-read ... to a fresh cheap-model agent." lines.
- `tests/test_cold_read_command.py::test_unconfigured_error_names_both_routes`: rename it `test_unconfigured_error_names_setting`; keep its asserts on `chitty.toml`, the setup example and the reader not running; replace the three manual-route asserts with one that `chitty guide cold-read` is not in stderr.
- `docs/plan/pipeline-and-feedback.md`, Cold read section: the reader's guide is passed by `chitty cold-read`, not by the planner; replace the paragraph about the Haiku `cold-reader` agent with one line saying readers here run through `cold_read_command` in `chitty.toml`.
- `AGENTS.md`: delete the Pi and Terra cold-read trial note (the command now lives in `chitty.toml`, set by `TASK-10367`).
- Delete `.claude/agents/cold-reader.md`.

Out of scope: `chitty guide cold-read <ID>` and its help examples in `src/chitty/cli.py`, which `chitty cold-read` uses to build the reader's prompt; `chitty.toml`, which `TASK-10367` changes. No property test: this removes text and one error branch with fixed output.

## Acceptance Criteria

- [ ] `tests/test_cold_read_command.py::test_unconfigured_error_names_setting` passes, and fails against the current error message.
- [ ] `rg -n 'cold-reader|fresh cheap-model' src AGENTS.md docs .claude` prints nothing, and `.claude/agents/cold-reader.md` no longer exists. Regression tests: `make test`.

## History

- 2026-12-05T23:58:39Z plan-loop → to-plan
- 2026-12-06T00:00:58Z plan-loop: renumbered from TASK-PQ8AB7
- 2026-12-06T13:35:34Z plan-loop: changed owner
- 2026-12-06T13:35:34Z plan-loop to-plan → planning
- 2026-12-06T13:36:27Z plan-loop: changed description, acceptance criteria
- 2026-12-06T13:36:27Z plan-loop planning → cold-read
- 2026-12-06T13:37:35Z plan-loop cold-read → planning
- 2026-12-06T13:37:40Z plan-loop planning → to-approve
- 2026-12-06T17:29:51Z human: changed owner
- 2026-12-06T17:29:51Z human to-approve → todo
