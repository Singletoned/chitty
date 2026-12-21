---
title: '`chitty init` says when the checkout is not on `main_branch`'
status: done
priority: high
depends_on:
  - TASK-10583
created: 2026-12-21
moved_from: TASK-HQD3SK
---

## Description

`chitty init` says nothing when the main checkout is on a branch other than the configured `main_branch`. In `strigil`, `main_branch` held an old feature branch, and `chitty init` on `main` kept it silently; someone found it only by reading `chitty.toml`. After `TASK-10583`, `init` may also choose a branch other than the current one for a new config, and the user should see that.

After a successful `chitty init`, on a new or existing config, print one line on stderr when the main checkout's current branch differs from the configured `main_branch`. The line names both branches and says to edit `main_branch` in the config file (`chitty.toml` or `pyproject.toml`, whichever holds the settings) if it is wrong. `init` never changes the existing value.

Print nothing:

- outside Git;
- when the main checkout's `HEAD` is detached;
- while a `chitty target` is set, because the main checkout is then on another branch on purpose.

The line is advice, not an order: `main_branch` may be right and the checkout elsewhere.

Out of scope: a `chitty check` warning (some repositories use another main branch on purpose), and correcting the value automatically.

No property test: the cases are a small fixed set, all listed below.

## Acceptance Criteria

- [x] `tests/test_init_main_branch.py::test_init_reports_branch_mismatch`: `chitty init` prints exactly one stderr line containing `main_branch`, which names the main checkout's branch, the configured branch and the config file, and says to edit it if it is wrong, in each case: an existing `chitty.toml` and an existing `[tool.chitty]` in `pyproject.toml`, each with `main_branch = "feature/x"` and the main checkout on `main` (the value is kept); and a new config made in a linked worktree on `plan/setup`, in a repository that has `main` and whose main checkout is on `feature/x`.
- [x] `tests/test_init_main_branch.py::test_init_silent_without_mismatch`: `chitty init` prints no stderr line containing `main_branch` when the branches match, outside Git, with a detached `HEAD`, or when `main_branch` is `main` and `chitty target feature/x` has put the main checkout on `feature/x`.

## Plan

Inspect init and Git helpers, add focused CLI tests for mismatch and silent cases, verify the mismatch tests fail before implementing advice, then run formatting and checks.

## Notes

### 2026-12-21T22:49:07Z lively-pearl-ibis

Before the fix, all three mismatch cases failed because no main_branch advice was printed; all four silent cases passed. The pyproject fixture initially lacked required config fields and was corrected before confirming its failure.

### 2026-12-21T22:49:38Z lively-pearl-ibis

The initial chitty.toml test accidentally put main_branch inside a table; corrected the fixture after the first implementation run. The worktree and pyproject cases independently demonstrated the missing advice before the fix. All focused tests now pass.

### 2026-12-21T22:56:09Z lively-pearl-ibis

The first review transition check was interrupted by the command timeout; the standalone make check and make test had already passed. Retrying the transition with a longer timeout.

### 2026-12-21T23:08:49Z daring-zinc-adder

Reviewed: implementation and complete diff inspected; make check and make test passed (2305 tests).
1: pass - test_init_reports_branch_mismatch passes in make test; applying the test to the merge base and running pytest -q tests/test_init_main_branch.py -k test_init_reports_branch_mismatch produced three failures, each len(lines) == 0 rather than 1.
2: pass - test_init_silent_without_mismatch passes in make test; injecting unconditional main_branch advice and running pytest -q tests/test_init_main_branch.py -k test_init_silent_without_mismatch produced four failures with ['main_branch injected'].

## Summary

Init now reports a main checkout branch mismatch on stderr, naming the configured branch and settings file, unless Git is absent, HEAD is detached, or a target is set. Focused tests and make check and make test pass.

## History

- 2026-12-21T21:03:47Z plan-loop → planning
- 2026-12-21T21:03:51Z plan-loop planning → cold-read
- 2026-12-21T21:04:21Z plan-loop: cold read
- 2026-12-21T21:04:23Z plan-loop cold-read → planning
- 2026-12-21T21:05:35Z plan-loop: changed acceptance criteria
- 2026-12-21T21:05:37Z plan-loop planning → cold-read
- 2026-12-21T21:06:01Z plan-loop: cold read
- 2026-12-21T21:06:03Z plan-loop cold-read → planning
- 2026-12-21T21:06:59Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:07:00Z plan-loop: changed acceptance criteria
- 2026-12-21T21:07:01Z plan-loop planning → cold-read
- 2026-12-21T21:07:23Z plan-loop: cold read
- 2026-12-21T21:07:24Z plan-loop cold-read → planning
- 2026-12-21T21:09:01Z plan-loop: changed owner
- 2026-12-21T21:09:01Z plan-loop planning → to-approve
- 2026-12-21T21:09:07Z plan-loop: renumbered from TASK-HQD3SK
- 2026-12-21T21:49:16Z human to-approve → todo
- 2026-12-21T22:43:02Z lively-pearl-ibis todo → doing
- 2026-12-21T22:47:48Z lively-pearl-ibis: ran work with agent_command
- 2026-12-21T22:47:58Z lively-pearl-ibis: wrote the plan
- 2026-12-21T22:49:07Z lively-pearl-ibis: changed notes
- 2026-12-21T22:49:38Z lively-pearl-ibis: changed notes
- 2026-12-21T22:53:02Z lively-pearl-ibis: changed summary
- 2026-12-21T22:56:09Z lively-pearl-ibis: changed notes
- 2026-12-21T22:59:11Z lively-pearl-ibis: changed owner
- 2026-12-21T22:59:11Z lively-pearl-ibis doing → review
- 2026-12-21T23:04:58Z daring-zinc-adder: ran review with agent_command
- 2026-12-21T23:08:49Z daring-zinc-adder: changed notes; ticked acceptance criteria
- 2026-12-21T23:08:49Z daring-zinc-adder review → done
