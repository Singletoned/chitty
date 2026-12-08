---
title: 'Run all modes: review, work, then plan'
status: done
labels:
  - epic:plan-loop
created: 2026-12-08
moved_from: TASK-JMVFCJ
---

## Description

Today planning and work need two loops: `chitty run --loop --mode plan` and `chitty run --loop`. `run` refuses `--mode plan` with any other `--mode` (`src/chitty/cli.py`, the first check in `run`). The person wants one loop that works right to left on the board: review first, then work, then plan only when there is nothing to review or work.

Review before work already holds: `run_next` (`src/chitty/run.py`) picks by `STATUSES = ("review", "doing", "todo")` in `src/chitty/selection.py`. So the only change is a fallback to planning.

- `src/chitty/cli.py` `run`: allow `--mode plan` together with `--mode work` and/or `--mode review`. Keep refusing `--mode plan` with `--owner`, `--errors`, `--ticket`, `--agent` or extra arguments, whatever other modes are given.
- When `plan` and at least one other mode are given, call `run_next` with the other modes. Its preflight, triage and pending landing still run first, as now: a failure or a landing ends the attempt without planning. Only if it raises `NoNextTicket` (no eligible review or work ticket), call `run_plan` instead. If `run_plan` also raises `NoNextTicket`, let it propagate as now (exit 3, idle summary). Put this in one function in `src/chitty/run.py` so `cli.py` stays thin; `--loop` needs no change, as it passes the modes on to each attempt.
- `--mode plan` alone and runs without `--mode` behave as today.
- Update the `--mode plan` bullet in `docs/plan/next-action-and-runner.md`, and give `--mode` on `run` a help text naming the order.

So the one command is `chitty run --loop --mode review --mode work --mode plan`. Making this the default for plain `chitty run` is out of scope: it would start planning sessions in repositories that have not asked for them.

Regression tests: the existing selection tests cover review before work. No property test: the only rule is "plan when `run_next` raises `NoNextTicket`", joining two external-process runs; the mode tuple is passed through unchanged, so examples cover it.

## Acceptance Criteria

- [x] New `tests/test_planning.py::test_run_all_modes_plans_when_queue_empty`: with `[plan_commands]` set to a fake script (as in `test_run_plan_starts_and_resumes`) and only a `to-plan` ticket, `chitty run --mode review --mode work --mode plan` plans it (a record appears under `.git/chitty/plan/`); run again while that record is still unanswered, it exits 3.
- [x] New `tests/test_planning.py::test_run_all_modes_works_before_planning`: with a fake `agent_command` (as in `tests/test_run_model_defaults.py`) and fake `[plan_commands]`, plus one `todo` and one `to-plan` ticket, `chitty run --mode review --mode work --mode plan` runs the agent on the `todo` ticket and starts no planning session; with `--mode review --mode plan` instead, the `todo` ticket is not worked and the `to-plan` ticket is planned.
- [x] `tests/test_planning.py::test_run_plan_mode_refusals` no longer refuses `--mode plan --mode work`, still refuses `--mode plan` with `--owner`, `--errors`, `--ticket` or `--agent` (also when `--mode work` is given too), and `make check` passes.

## Plan

Add a runner-level planning fallback only after an idle work/review attempt, preserve plan-only behavior and option refusals, and cover ordering and idle behavior with fake agents. Update runner help and design documentation, then run checks and tests.

## Notes

### 2026-12-08T12:14:39Z calm-khaki-wren

Both new combined-mode tests failed before the fix because the CLI rejected mixed modes; they pass after the change. Decided: repeated plan-only modes run planning alone, because repeated mode flags select the same mode rather than adding another mode.

### 2026-12-08T12:23:31Z kind-khaki-falcon

Reviewed: Combined modes select work/review before planning and retain plan restrictions.
1: pass - test_run_all_modes_plans_when_queue_empty passes; applied to merge base, pytest failed with exit 2 because mixed modes were refused.
2: pass - test_run_all_modes_works_before_planning passes; applied to merge base, pytest failed with exit 2 because mixed modes were refused.
3: pass - test_run_plan_mode_refusals and make check pass; the combined-mode tests prove acceptance of mixed modes. make test: 1827 passed, 759 subtests passed.

## Summary

Combined review/work/plan runs now fall back to planning only when work selection is idle; plan option restrictions remain. Updated help and runner design. Verified make check, make test, and the planning tests.

## History

- 2026-12-08T09:40:06Z daring-bronze-wren → planning
- 2026-12-08T09:40:17Z daring-bronze-wren: changed acceptance criteria
- 2026-12-08T09:40:20Z daring-bronze-wren: changed acceptance criteria
- 2026-12-08T09:40:22Z daring-bronze-wren: changed acceptance criteria
- 2026-12-08T09:40:30Z daring-bronze-wren planning → cold-read
- 2026-12-08T09:40:59Z daring-bronze-wren: cold read
- 2026-12-08T09:41:03Z daring-bronze-wren cold-read → planning
- 2026-12-08T09:41:24Z daring-bronze-wren: changed description, acceptance criteria
- 2026-12-08T09:41:35Z daring-bronze-wren planning → cold-read
- 2026-12-08T09:42:03Z daring-bronze-wren: cold read
- 2026-12-08T09:42:07Z daring-bronze-wren cold-read → planning
- 2026-12-08T09:42:15Z daring-bronze-wren planning → todo
- 2026-12-08T09:42:19Z daring-bronze-wren: renumbered from TASK-JMVFCJ
- 2026-12-08T12:07:42Z calm-khaki-wren todo → doing
- 2026-12-08T12:10:10Z calm-khaki-wren: ran work with agent_command
- 2026-12-08T12:10:25Z calm-khaki-wren: wrote the plan
- 2026-12-08T12:14:39Z calm-khaki-wren: changed notes, summary
- 2026-12-08T12:16:45Z calm-khaki-wren: changed owner
- 2026-12-08T12:16:45Z calm-khaki-wren doing → review
- 2026-12-08T12:19:56Z kind-khaki-falcon: ran review with agent_command
- 2026-12-08T12:23:31Z kind-khaki-falcon: changed notes; ticked acceptance criteria
- 2026-12-08T12:23:31Z kind-khaki-falcon review → done
