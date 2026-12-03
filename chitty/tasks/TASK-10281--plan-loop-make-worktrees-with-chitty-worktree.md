---
title: "Plan loop: make worktrees with `chitty worktree`"
status: to-approve
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10282
created: 2026-12-03
moved_from: TASK-M2RBN5
---

## Description

`run` in `scripts/plan_loop.py` makes each planning worktree with `git worktree add` and no setup, so `.venv/bin/chitty` is missing there and cold readers fail (exit 127).

Replace that call with `chitty worktree plan loop-<lower-case ID>` (using the script's `chitty` variable) and use the path, the only thing it prints on stdout. Let its stderr through: `command(..., capture=True)` hides it. Branch and directory keep today's names: `plan/loop-task-1` and `.worktrees/plan-loop-task-1`. If the command fails, the script raises as it does today when `git worktree add` fails, leaving the ticket claimed.

When a session fails, `run` removes the worktree only if `git status --porcelain --ignored` is empty. Setup leaves ignored files (such as `.venv/` and `.chitty/`), so keep the other two checks (no record, no commits) but compare that output with what it printed just after the worktree was made, and treat the worktree as clean when they match. `git worktree remove` already removes ignored files.

Out of scope: the cold-reader agent file (`TASK-10267`); resuming sessions; what happens to a claimed ticket when setup fails.

## Acceptance Criteria

- [ ] Test `tests/test_plan_loop.py::test_worktree_is_set_up`: with a committed `setup` in `chitty.toml` (added by the test) that writes a Git-ignored file, that file is in the worktree when the fake agent starts (the test extends `AGENT` to log it).
- [ ] Test `tests/test_plan_loop.py::test_failed_session_after_setup_is_cleaned_up`: with the same `setup`, a session that fails leaving no work removes the worktree and returns the ticket to `to-plan` with no owner; one that leaves another ignored file (a new `FAIL_MODE`) keeps the worktree and claim. (Two fixed cases around external processes, so no property.)
- [ ] Regression tests: `.venv/bin/pytest tests/test_plan_loop.py` passes.

## History

- 2026-12-03T13:06:30Z plan-loop → planning
- 2026-12-03T13:07:01Z plan-loop: changed dependencies
- 2026-12-03T13:07:11Z plan-loop planning → cold-read
- 2026-12-03T13:08:29Z plan-loop: changed description, acceptance criteria
- 2026-12-03T13:08:29Z plan-loop cold-read → planning
- 2026-12-03T13:08:41Z plan-loop: changed owner
- 2026-12-03T13:08:41Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-M2RBN5
