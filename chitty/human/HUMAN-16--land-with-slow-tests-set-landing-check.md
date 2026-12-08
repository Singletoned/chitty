---
title: 'Land with slow tests: set `landing_check`'
status: dropped
labels:
  - epic:TASK-10152
  - owner:human
depends_on:
  - TASK-10177
created: 2026-12-01
moved_from: HUMAN-AMJ8D5
---

## Description

After `TASK-10177` lands, `make check` leaves out tests marked `slow`, and `chitty run` lands tickets with `check = "make check"`. Decided with the person, 2026-11-22: landing runs every test. `chitty.toml` cannot change on a ticket branch, so set it here.

Add `landing_check = "make check INCLUDE_SLOW_TESTS=1"` to `chitty.toml` on the line after `check = "make check"` (before the first `[table]`). Landing then runs it in place of `check`. Use a plain worktree, as `HUMAN-13` describes: `git worktree add -b landing-slow-tests .worktrees/landing-slow-tests main`, edit and commit there, run `make check` there, then in the main checkout `git merge --ff-only landing-slow-tests`, and remove the worktree and branch. If `HUMAN-13` later sets `landing_check` to `sh scripts/check_linux.sh`, that also runs every test after `TASK-10177`.

## Acceptance Criteria

- [ ] `git show main:chitty.toml | uv run python -c "import sys, tomllib; print(tomllib.load(sys.stdin.buffer)[\"landing_check\"])"` prints `make check INCLUDE_SLOW_TESTS=1`

## Notes

### 2026-12-08T08:45:36Z daring-bronze-wren

Dropped as superseded: `chitty.toml` already sets `landing_check = "sh scripts/check_linux.sh"` (HUMAN-13), which runs every test, as this ticket says it would. `TASK-10177` (slow marker) is still in backlog, so nothing is excluded from `check` either.

## Summary

Superseded: landing_check already runs the Linux check, which runs every test.

## History

- 2026-12-01T14:40:20Z plan-loop → todo
- 2026-12-01T14:41:46Z plan-loop todo → cold-read
- 2026-12-01T14:42:17Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:42:17Z plan-loop cold-read → todo
- 2026-12-01T14:42:20Z plan-loop: renumbered from HUMAN-AMJ8D5
- 2026-12-01T20:10:47Z plan-loop: changed dependencies, description
- 2026-12-01T20:10:53Z plan-loop: changed description
- 2026-12-08T08:45:36Z daring-bronze-wren: changed notes, summary
- 2026-12-08T08:45:36Z daring-bronze-wren todo → dropped
