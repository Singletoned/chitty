---
title: '`Missing plan_commands`: show where and how to set it'
status: done
created: 2026-12-07
moved_from: TASK-JB3XMC
---

## Description

`chitty run --mode plan` in a project without `[plan_commands]` stops with only `Missing plan_commands: start, resume`. It does not say which file holds the setting or what the commands look like, so users (shelfpath, echonomicon) had to have an agent read Chitty's own `chitty.toml` to find the format. `chitty join` on a planning record says only `Missing plan_commands.join`.

Add a pure function `plan_commands_error(missing: list[str]) -> str` in `src/chitty/planning.py`. Its message:

- names the missing keys, as today;
- says to add a `[plan_commands]` table to `chitty.toml` (or `[tool.chitty.plan_commands]` in `pyproject.toml`);
- ends with an example `[plan_commands]` table setting all three keys, `start`, `resume` and `join`, with the placeholders `PlanCommands` in `src/chitty/config.py` requires (`{session}` and `{prompt}` for `start` and `resume`, `{session}` for `join`), for example `claude --session-id {session} -p {prompt}`, `claude --resume {session} -p {prompt}` and `claude --resume {session}`.

Raise `ChittyError(plan_commands_error(...))` from both places that raise these errors today: `run_plan` (missing `start` or `resume`) and `join_session` (missing `join`), both in `src/chitty/planning.py`.

Out of scope:

- The `cannot determine actor` error printed after the loop stops: `TASK-10417` owns it.
- A commented `[plan_commands]` template from `chitty init`: the error now shows the format at the moment it is needed, and `chitty init` would add lines to every project, most of which never plan with the loop.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_planning.py::test_plan_commands_error`: for any non-empty subset of `start`, `resume` and `join`, in any order, the message from `plan_commands_error` has a part before the line that is exactly `[plan_commands]` which names `chitty.toml` and lists exactly the given keys, in the given order (for example `Missing plan_commands: start, resume`); and the text from that line to the end parses with `tomllib` into a `plan_commands` table that `PlanCommands.model_validate` accepts with all three keys set. Stub the function first so the test fails rather than erroring at import.
- [x] `tests/test_planning.py::test_run_plan_needs_plan_commands` also asserts the first refusal's stderr contains `[plan_commands]` and `chitty.toml`. Fails today.
- [x] New test `tests/test_planning.py::test_join_session_needs_join_command`: with a valid planning record for `TASK-1` (as in `test_join_session_cli`) and a `[plan_commands]` table that has `start` and `resume` but no `join`, `chitty join TASK-1` exits 1 and its stderr contains `plan_commands: join`, `[plan_commands]` and `chitty.toml`. Fails today.
- [x] Regression tests: `tests/test_planning.py::test_join_session_cli`, `tests/test_planning.py::test_run_plan_mode_refusals`.

## Plan

Add a shared actionable configuration error, cover its TOML example with a property test and both CLI refusals with regression tests, then run formatting and checks.

## Notes

### 2026-12-10T03:47:06Z lively-pearl-eel

Before the fix, all three targeted tests failed: the stub lacked the example, run omitted configuration guidance, and join reported plan_commands.join. All five targeted and regression tests passed after the fix.

### 2026-12-10T03:58:12Z friendly-yellow-yellowhammer

Reviewed:
1: pass - test_plan_commands_error passes; on the merge base with a stub it fails because the TOML example is absent.
2: pass - test_run_plan_needs_plan_commands passes; on the merge base it fails because stderr lacks [plan_commands].
3: pass - test_join_session_needs_join_command passes; on the merge base it fails with Missing plan_commands.join.
4: pass - test_join_session_cli and test_run_plan_mode_refusals both pass. All five tests ran via .venv/bin/python -m pytest -q; make check passes.

## Summary

Both planning run and join now show the missing keys, configuration locations and a valid three-command TOML example. Property and CLI tests cover the errors; targeted regressions and make check pass.

## History

- 2026-12-07T22:16:33Z kind-ochre-toad → backlog
- 2026-12-07T22:16:33Z kind-ochre-toad: changed notes
- 2026-12-07T22:20:38Z kind-ochre-toad: changed notes
- 2026-12-07T22:21:17Z kind-ochre-toad backlog → to-plan
- 2026-12-07T22:22:17Z kind-ochre-toad: renumbered from TASK-JB3XMC
- 2026-12-07T22:35:50Z kind-ochre-toad: changed notes
- 2026-12-07T23:58:30Z plan-loop: changed owner
- 2026-12-07T23:58:30Z plan-loop to-plan → planning
- 2026-12-08T00:16:20Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-08T00:16:47Z plan-loop: changed acceptance criteria
- 2026-12-08T00:17:01Z plan-loop: changed acceptance criteria
- 2026-12-08T00:17:18Z plan-loop planning → cold-read
- 2026-12-08T00:17:47Z plan-loop: cold read
- 2026-12-08T00:17:50Z plan-loop cold-read → planning
- 2026-12-08T00:18:01Z plan-loop: changed acceptance criteria
- 2026-12-08T00:18:03Z plan-loop: changed acceptance criteria
- 2026-12-08T00:18:06Z plan-loop: changed acceptance criteria
- 2026-12-08T00:18:13Z plan-loop planning → cold-read
- 2026-12-08T00:18:32Z plan-loop: cold read
- 2026-12-08T00:18:34Z plan-loop cold-read → planning
- 2026-12-08T00:18:39Z plan-loop planning → to-approve
- 2026-12-09T22:45:16Z human: changed owner
- 2026-12-09T22:45:16Z human to-approve → todo
- 2026-12-10T02:28:26Z lively-pearl-eel todo → doing
- 2026-12-10T02:46:57Z lively-pearl-eel: ran work with agent_command
- 2026-12-10T02:47:09Z lively-pearl-eel: wrote the plan
- 2026-12-10T03:47:06Z lively-pearl-eel: changed notes
- 2026-12-10T03:47:26Z lively-pearl-eel: changed summary
- 2026-12-10T03:52:53Z lively-pearl-eel: changed owner
- 2026-12-10T03:52:53Z lively-pearl-eel doing → review
- 2026-12-10T03:57:18Z friendly-yellow-yellowhammer: ran review with agent_command
- 2026-12-10T03:58:12Z friendly-yellow-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-10T03:58:12Z friendly-yellow-yellowhammer review → done
