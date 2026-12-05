---
title: "Plan loop code: move into `chitty.planning`"
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10336
created: 2026-12-05
moved_from: TASK-EY884N
---

## Description

First step of moving the plan loop from `scripts/plan_loop.py` into Chitty (parent `TASK-10157`): move its code, with no change in behaviour, so the next tickets can wire it into `chitty` commands.

- Move every function of the script except `serve`, `render_page`, `edit_arguments`, `answers_from_form`, `markdown`, `run`, `resume` and the `__main__` block into a new `src/chitty/planning.py`, under the same names, with `AGENT_COMMAND`, `REQUIRED`, `OUTCOMES`, `WAITING_LIMIT` and `WAITING_STATUSES`. Include `TASK-10336`'s changes, which land first.
- The script imports them from `chitty.planning` and keeps working as now.
- Move the matching tests from `tests/test_plan_loop.py` to `tests/test_planning.py`, unchanged apart from imports and `plan_loop.` references to moved names.
- Move `scripts/plan_loop_prompt.md` to package data at `src/chitty/plan_prompt.md` (not `roles/`: it is not a guide), replacing "Cold-read with the cold-reader agent" with "Cold-read as the planning guide says", since it will reach every repository. `chitty.planning.prompt_template()` returns its text (`importlib.resources`); the script's `run()` uses that.

Out of scope: any change to behaviour or commands (`TASK-10353` and later).

## Acceptance Criteria

- [x] Regression tests: the moved tests in `tests/test_planning.py` pass, importing from `chitty.planning`, and `tests/test_plan_loop.py` still passes for what stays in the script.

## Plan

Move shared planning functions and constants into the package, load the prompt as a package resource, and split existing tests by ownership. Preserve script behavior and verify formatting, checks, and tests.

## Notes

### 2026-12-05T09:28:16Z nimble-fawn-raven

Reviewed: Moved functions and tests preserve the existing behavior; the prompt is loaded from package resources.
1: pass - `.venv/bin/python -m pytest -q tests/test_plan_loop.py tests/test_planning.py` (22 passed); `make check` passed.

## Summary

Moved shared planning loop functions and prompt into the package, and split the regression tests. Verified make check, make test (1632 passed), and wheel prompt inclusion.

## History

- 2026-12-05T08:46:41Z witty-silver-jay → planning
- 2026-12-05T08:48:17Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:48:39Z witty-silver-jay planning → cold-read
- 2026-12-05T08:52:11Z witty-silver-jay: changed title, dependencies, description, acceptance criteria
- 2026-12-05T08:52:11Z witty-silver-jay cold-read → planning
- 2026-12-05T08:52:29Z witty-silver-jay: changed description
- 2026-12-05T08:53:08Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:10Z witty-silver-jay: changed description
- 2026-12-05T08:55:45Z witty-silver-jay cold-read → planning
- 2026-12-05T08:55:48Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-EY884N
- 2026-12-05T09:17:42Z intrepid-coral-crane todo → doing
- 2026-12-05T09:19:57Z intrepid-coral-crane: wrote the plan
- 2026-12-05T09:22:43Z intrepid-coral-crane: changed summary
- 2026-12-05T09:24:39Z intrepid-coral-crane: changed owner
- 2026-12-05T09:24:39Z intrepid-coral-crane doing → review
- 2026-12-05T09:28:16Z nimble-fawn-raven: changed notes; ticked acceptance criteria
- 2026-12-05T09:28:16Z nimble-fawn-raven review → done
