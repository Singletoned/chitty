---
title: 'Landing: run `setup` in the main checkout after fast-forward'
status: done
labels:
  - bug
  - epic:TASK-10153
priority: high
created: 2026-12-16
moved_from: TASK-FDZ9BK
---

## Description

Landing runs the configured `setup` only in the ticket worktree. The main checkout's environment is never refreshed, so when a landed branch adds a dependency, tools run from the main checkout break. On 2026-12-12, landing TASK-10472 added `tomlkit`; every `.venv/bin/chitty` command in the main checkout then failed with `ModuleNotFoundError: No module named 'tomlkit'` until someone ran `make install` by hand. `AGENTS.md` tells agents to use that `chitty`, so all agents and the runner broke.

Change: at the end of the shared code-landing step (`_land_code_locked` in `src/chitty/run.py`, which every code landing uses), after worktree and branch cleanup (which may warn and leave either behind), run the configured `setup` in the main checkout, still under the landing lock. Run it after every code landing: Chitty cannot know which files hold a project's dependencies, and `setup` is meant to be safe to repeat.

If that setup fails, the landing still counts: the ticket stays `done`, and nothing is rolled back or moved to `error`. Fail loudly instead, with an error that names the main checkout and where the setup output is. `chitty land` exits non-zero with it; `chitty run` sends it to `error_reporter`.

Update the Landing section of `docs/plan/next-action-and-runner.md`.

Out of scope: ticket-only and `plan/` landings, which change no code. Also out of scope: limiting setup to dependency-file changes, and refreshing the main checkout when `main` moves in other ways (`git pull`, `make release`).

No property test: this runs an external command in a fixed place, with no pure logic to vary.

## Acceptance Criteria

- [x] A new test in `tests/test_land.py` shows that after `chitty land` lands a ticket branch, `setup` has run in the main checkout and saw the landed commit (for example, a setup script that copies a file only the branch adds into a marker).
- [x] A new test in `tests/test_land.py` shows that when `setup` succeeds in the worktree but fails in the main checkout, `chitty land` exits non-zero with an error naming the main checkout and the setup output location, while `main` contains the branch, the ticket is `done`, and the worktree is gone.
- [x] A new test in `tests/test_run_main_setup.py` shows that under `chitty run`, the same failure reaches `error_reporter` and the landed ticket stays `done`.

## Plan

Add failing landing and runner integration tests for main-checkout setup, then run setup after cleanup under the landing lock with a clear post-landing error; update landing documentation and verify.

## Notes

### 2026-12-17T17:55:04Z eager-teal-crane

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-10510/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10510-20261217175226144786Z.log`)

### 2026-12-17T19:06:09Z intrepid-russet-heron

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-10510/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10510-20261217190345925095Z.log`)

### 2026-12-17T20:32:41Z sunny-navy-kestrel

Before the fix, all three new tests failed as expected: no main marker, and both land and run exited successfully instead of reporting main setup failure.

### 2026-12-17T21:26:49Z jolly-indigo-crane

Reviewed:
1: pass - test_land_refreshes_main_setup passes; with branch tests applied to merge base and PYTHONPATH set to its src, pytest fails with missing marker.
2: pass - test_land_main_setup_failure_keeps_landing passes; same base pytest fails because land exits 0 instead of 1.
3: pass - test_runner_reports_main_setup_failure_after_landing passes; same base pytest fails because run exits 0 instead of 1. make check passes.

## Summary

Code landings refresh setup in the main checkout after cleanup under the landing lock. Failures report the checkout and log without changing the landed ticket; runner failures reach error_reporter. Three integration tests failed before the fix and pass after it; make check and make test pass.

## History

- 2026-12-16T20:54:26Z golden-white-urchin → backlog
- 2026-12-16T20:54:28Z golden-white-urchin: changed notes
- 2026-12-16T20:58:42Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:42Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-FDZ9BK
- 2026-12-17T10:56:27Z plan-loop: changed owner
- 2026-12-17T10:56:27Z plan-loop to-plan → planning
- 2026-12-17T10:57:30Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T10:57:40Z plan-loop: changed description
- 2026-12-17T10:57:42Z plan-loop planning → cold-read
- 2026-12-17T10:58:22Z plan-loop: cold read
- 2026-12-17T10:58:23Z plan-loop cold-read → planning
- 2026-12-17T10:58:31Z plan-loop: changed acceptance criteria
- 2026-12-17T10:58:33Z plan-loop planning → cold-read
- 2026-12-17T10:59:11Z plan-loop: cold read
- 2026-12-17T10:59:12Z plan-loop cold-read → planning
- 2026-12-17T10:59:28Z plan-loop: changed description, acceptance criteria
- 2026-12-17T10:59:29Z plan-loop planning → cold-read
- 2026-12-17T11:00:09Z plan-loop: cold read
- 2026-12-17T11:00:11Z plan-loop cold-read → planning
- 2026-12-17T11:00:21Z plan-loop: changed description
- 2026-12-17T11:00:23Z plan-loop planning → cold-read
- 2026-12-17T11:00:57Z plan-loop: cold read
- 2026-12-17T11:00:58Z plan-loop cold-read → planning
- 2026-12-17T11:01:05Z plan-loop: changed description
- 2026-12-17T11:01:05Z plan-loop planning → to-approve
- 2026-12-17T11:01:27Z plan-loop: changed owner
- 2026-12-17T14:53:21Z human to-approve → todo
- 2026-12-17T17:52:26Z eager-teal-crane todo → doing
- 2026-12-17T17:55:04Z eager-teal-crane: changed notes
- 2026-12-17T17:55:04Z eager-teal-crane doing → todo
- 2026-12-17T19:03:46Z intrepid-russet-heron todo → doing
- 2026-12-17T19:06:09Z intrepid-russet-heron: changed notes
- 2026-12-17T19:06:09Z intrepid-russet-heron doing → todo
- 2026-12-17T20:26:58Z sunny-navy-kestrel todo → doing
- 2026-12-17T20:31:36Z sunny-navy-kestrel: ran work with agent_command
- 2026-12-17T20:31:46Z sunny-navy-kestrel: wrote the plan
- 2026-12-17T20:32:41Z sunny-navy-kestrel: changed notes
- 2026-12-17T20:37:02Z sunny-navy-kestrel: changed summary
- 2026-12-17T20:40:38Z sunny-navy-kestrel: changed owner
- 2026-12-17T20:40:38Z sunny-navy-kestrel doing → review
- 2026-12-17T21:25:06Z jolly-indigo-crane: ran review with agent_command
- 2026-12-17T21:26:49Z jolly-indigo-crane: changed notes; ticked acceptance criteria
- 2026-12-17T21:26:49Z jolly-indigo-crane review → done
