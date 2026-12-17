---
title: 'Plan loop: refuse when `cold_read_command` is unset'
status: todo
labels:
  - epic:plan-loop
created: 2026-12-17
moved_from: TASK-DJSBDR
---

## Description

`chitty run --mode plan` starts planning sessions whose prompt and planning guide require `chitty cold-read`. When `[plan_commands]` is set but `cold_read_command` is not, every session hits `cold_read_command is not configured` at its first cold read. The planner then improvises a cold read by hand or skips it. This happened in project sump.

Make the plan loop refuse to start, before it claims a ticket or starts an agent, when `cold_read_command` is unset. Like `chitty cold-read`'s error (`src/chitty/run.py`), the message names `chitty.toml` and shows the line to add. The check runs only when planning would start: `chitty run --mode plan` alone, or the plan fallback when `--mode plan` is combined with work or review and nothing else is ready. Ready work or review still runs without the setting.

Decided: refuse rather than warn. A warning scrolls past in a loop, and every session would still fail. Falling back to `agent_command` was rejected: that agent writes, uses a costly model, and is not the cheap, different reader a cold read needs.

Out of scope: a `chitty check` warning (`TASK-10511` excludes it, as it would nag repositories that never plan); adding the line to `chitty init` (`TASK-10511`); validating the command's contents beyond what `chitty cold-read` already does when it runs.

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_run_plan_needs_cold_read_command`, run for both `--mode plan` and `--mode work --mode plan` with a `to-plan` ticket and nothing to work on: with valid `[plan_commands]` (`start` and `resume` set to commands that would leave a marker file) and no `cold_read_command`, `chitty run` exits non-zero, stderr contains `cold_read_command = "pi -p {prompt}"` and `chitty.toml`, the marker file does not exist, and the ticket is still `to-plan`. It fails today because the loop starts the session. No property test: two fixed invocations, both tested.
- [ ] New test `tests/test_planning.py::test_run_work_with_plan_fallback_needs_no_cold_read_command`: with no `cold_read_command` and a ready `todo` ticket, `chitty run --mode work --mode plan` starts the work agent as it does today. Regression test: it passes before and after the change.
- [ ] Existing plan-loop tests still pass, after adding a `cold_read_command` to their configuration where needed. Regression tests: `tests/test_planning.py`, `tests/test_planning_worktrees.py`, `tests/test_cold_read_command.py`.

## History

- 2026-12-17T20:20:52Z able-zinc-jay → backlog
- 2026-12-17T20:20:53Z able-zinc-jay: changed notes
- 2026-12-17T20:22:18Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DJSBDR
- 2026-12-17T20:30:31Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:08:01Z plan-loop: changed owner
- 2026-12-17T22:08:01Z plan-loop to-plan → planning
- 2026-12-17T22:09:10Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T22:09:19Z plan-loop planning → cold-read
- 2026-12-17T22:10:00Z plan-loop: cold read
- 2026-12-17T22:10:07Z plan-loop cold-read → planning
- 2026-12-17T22:10:31Z plan-loop: changed description, acceptance criteria
- 2026-12-17T22:10:42Z plan-loop planning → cold-read
- 2026-12-17T22:11:25Z plan-loop: cold read
- 2026-12-17T22:11:28Z plan-loop cold-read → planning
- 2026-12-17T22:11:44Z plan-loop: changed description, acceptance criteria
- 2026-12-17T22:11:47Z plan-loop planning → cold-read
- 2026-12-17T22:12:13Z plan-loop: cold read
- 2026-12-17T22:12:15Z plan-loop cold-read → planning
- 2026-12-17T22:12:23Z plan-loop planning → to-approve
- 2026-12-17T22:12:42Z plan-loop: changed owner
- 2026-12-17T23:12:47Z human to-approve → todo
