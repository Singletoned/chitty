---
title: Add `scripts/plan_loop.py resume ID` to join a planning session by hand
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10158
  - TASK-10155
created: 2026-11-30
moved_from: TASK-NGZVEP
---

## Description

Part of the planning loop (`epic:plan-loop`). The person wants to jump into the session that planned a ticket and talk it through with Claude, for example after pressing **Needs conversation** on the review page.

`scripts/plan_loop.py resume <ID>` reads `var/plan-loop/<ID>.yaml` (any outcome) and runs the agent interactively in the record's `cwd`: the words of `AGENT_COMMAND`, then `--resume <session>`. Claude looks sessions up by working directory, so it must run in `cwd`. It uses the same environment as `run` (`PATH` and `CHITTY_ACTOR=plan-loop`), so the session can still edit its claimed ticket.

So that two processes never drive one session, one helper (for example `hold_session_lock(ID)`) takes an exclusive non-blocking `flock` on `var/plan-loop/<ID>.lock` (only `*.yaml` files are records), creating the file as needed. `run` holds it around every agent session, new or resumed (`TASK-10155`); `resume` holds it too and refuses, naming the lock path, if it is held. `run` skips answered records whose lock is held.

After talking, Claude in that session rewrites the record and either finishes the plan or clears `discuss`; the session already has the loop prompt, so this needs no extra wiring.

Out of scope: listing sessions (the review page shows the resume command), and Pi or other agents.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopJoin::test_resume_runs_session_interactively`: `resume <ID>` runs the words of `AGENT_COMMAND` followed by `--resume <session>` (no `-p`) in the record's `cwd`, attached to the terminal, and exits with the agent's exit code; an ID with no record exits non-zero naming the missing record path.
- [x] `tests/test_plan_loop.py::TestPlanLoopJoin::test_resume_refuses_running_session`: while `run` has a session going for a ticket (a fake agent that signals it has started, then waits), `resume <ID>` exits non-zero saying the loop is running that session; once `run` ends, `resume <ID>` succeeds.

## Plan

Share a non-blocking session lock and agent environment between run and interactive resume; test terminal inheritance, exit codes, missing records and concurrent sessions.

## Notes

Baseline: all three TestPlanLoopJoin tests fail against the original script; make check passes with the implementation.

Reviewed: make check passed (1484 tests); full diff inspected.
1: pass - TestPlanLoopJoin::test_resume_runs_session_interactively passed; with branch tests applied to merge base, pytest failed because resume returned usage instead of the missing record path.
2: pass - TestPlanLoopJoin::test_resume_refuses_running_session passed; with branch tests applied to merge base, pytest failed because resume returned usage instead of the lock message. test_run_skips_locked_answered_record also passed and failed on the merge base.

## Summary

Added interactive session resume with shared non-blocking locks for new and answered sessions. Tests cover environment, inherited input, exit status, missing records and concurrent locking.

## History

- 2026-11-30T21:38:32Z vivid-khaki-otter → planning
- 2026-11-30T21:39:00Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:39:54Z vivid-khaki-otter: changed dependencies, description, acceptance criteria
- 2026-11-30T21:41:21Z vivid-khaki-otter: changed description
- 2026-11-30T21:42:25Z vivid-khaki-otter: changed description
- 2026-11-30T21:42:44Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:46Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-NGZVEP
- 2026-11-30T23:32:00Z mellow-bronze-vole todo → doing
- 2026-11-30T23:34:24Z mellow-bronze-vole: wrote the plan
- 2026-11-30T23:37:53Z mellow-bronze-vole: changed notes, summary
- 2026-11-30T23:40:05Z mellow-bronze-vole doing → review
- 2026-11-30T23:45:50Z eager-amber-otter: changed notes; ticked acceptance criteria
- 2026-11-30T23:45:50Z eager-amber-otter review → done
