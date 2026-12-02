---
title: "`chitty cold-read` unconfigured error names both routes"
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

When `cold_read_command` is not set, `chitty cold-read <ID>` fails with only `Error: cold_read_command is not configured`. A planner in another repository ran seven of these in parallel and all failed the same way, with no hint of what to do next. The plan guide (`src/chitty/roles/plan.md`) already names both routes, but an agent that tries the command first should not need to go back to it.

Change the error raised in `cold_read` in `src/chitty/run.py` so it also says:

- how to set it up: add `cold_read_command` to `chitty.toml`, with an example such as `cold_read_command = "pi -p {prompt}"` (the example used in `docs/plan/config.md`);
- the manual route: give the output of `chitty guide cold-read <ID>` (the ID as the user typed it) to a fresh cheap-model agent. That command needs the ticket in `cold-read` in this checkout, so the message says so.

Keep it to one `ChittyError` of a few short lines. The other `cold_read_command` errors (invalid quoting, missing `{prompt}`) stay as they are.

The config check runs before the status check (which lives in `guide()` in `src/chitty/store.py`), so the new test needs no particular ticket status.

Out of scope: making `chitty guide plan` change its text depending on whether `cold_read_command` is set. The guide already gives both routes with the condition.

Files: `src/chitty/run.py` (`cold_read`), `tests/test_cold_read_command.py`.

No property test: this is one fixed message for one input state.

## Acceptance Criteria

- [x] New test `tests/test_cold_read_command.py::TestColdReadCommand::test_unconfigured_error_names_both_routes`: with no `cold_read_command` in `chitty.toml`, `chitty cold-read TASK-1` exits 1, stderr contains `chitty.toml` and `chitty guide cold-read TASK-1`, and the reader script is not run. It fails before the change. Regression tests: `tests/test_cold_read_command.py::TestColdReadCommand::test_invalid_commands`.

## Plan

Add a focused CLI regression test and confirm it fails; then expand the unconfigured error with the configuration example and manual guide route, run formatting and checks, and commit.

## Notes

### 2026-12-02T20:10:04Z plucky-fawn-puffin

The new focused test failed against the original code: stderr did not contain chitty.toml.

### 2026-12-02T20:17:39Z open-hazel-falcon

Reviewed: The unconfigured error gives both routes and the required checkout status.
1: pass - The focused test and test_invalid_commands pass (2 passed, 3 subtests); applying the focused test at the merge base and running it with PYTHONPATH pointing to that checkout fails because stderr lacks chitty.toml. make check passes.

## Summary

The unconfigured cold-read error now gives the chitty.toml example and manual fresh-agent guide route. The new CLI test failed before the fix and passes afterward; make check passed.

## History

- 2026-12-02T15:48:12Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:12Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:14Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:19Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T19:56:39Z plan-loop: changed owner
- 2026-12-02T19:56:39Z plan-loop to-plan → planning
- 2026-12-02T19:57:04Z plan-loop: changed title, description
- 2026-12-02T19:57:04Z plan-loop planning → cold-read
- 2026-12-02T19:57:13Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-02T19:57:47Z plan-loop: changed description
- 2026-12-02T19:57:47Z plan-loop cold-read → planning
- 2026-12-02T19:57:50Z plan-loop planning → to-approve
- 2026-12-02T20:02:13Z human: changed owner
- 2026-12-02T20:02:13Z human to-approve → todo
- 2026-12-02T20:07:33Z plucky-fawn-puffin todo → doing
- 2026-12-02T20:09:50Z plucky-fawn-puffin: wrote the plan
- 2026-12-02T20:10:04Z plucky-fawn-puffin: changed notes
- 2026-12-02T20:12:37Z plucky-fawn-puffin: changed summary
- 2026-12-02T20:15:50Z plucky-fawn-puffin doing → review
- 2026-12-02T20:17:39Z open-hazel-falcon: changed notes; ticked acceptance criteria
- 2026-12-02T20:17:39Z open-hazel-falcon review → done
