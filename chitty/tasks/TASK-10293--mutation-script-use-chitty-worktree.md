---
title: 'Mutation script: use `chitty worktree`'
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10290
  - TASK-10287
created: 2026-12-03
moved_from: TASK-RBTG5P
---

## Description

The person decided (2026-12-03) that everything that creates a worktree should use `chitty worktree`. The mutation script runs `git worktree add --detach` on `.worktrees/mutate-<time>` at `main`, then `make install`. Use `chitty worktree detached mutate-<time>` (`TASK-10290`) for both: it makes `.worktrees/detached-mutate-<time>` at `main`, runs the configured `setup` (here `make install`) and prints only the path on stdout.

`TASK-10287` moves the script from `scripts/mutate.py` to `src/chitty_dev/mutate.py`. In `main()` there:

- Replace the `git worktree add` and `make install` calls with that command, and use the path it prints, without the newline. Run the `chitty` beside `sys.executable`, so a global one is never used.
- Run it before the `try`. If it fails, the script raises as today and Chitty's error on stderr names the worktree, which stays so that its `.chitty/check.log` can be read. Today a failed install removes the worktree. After a successful setup the worktree is always removed, as today.

In `tests/test_mutate.py`, commit a `chitty.toml` in the `root` fixture: `CONFIG` from `tests/support.py` plus a top-level `setup = "make install"`. Make `run_script` pass `env=isolated_environ(os.environ, tmp_path, shadow_root)` (same file; `shadow_root` is a fixture in `tests/conftest.py`), so `chitty` never touches the real home. Put the fixture repository in a subdirectory of `tmp_path` so that home is outside it. `run_script` and `install` otherwise stay as `TASK-10287` leaves them, apart from criterion 1's branch record.

Out of scope: `scripts/release.sh` (`TASK-10292`), and which Python runs mutmut.

No property test: the change only runs other programs.

## Acceptance Criteria

- [x] Test `tests/test_mutate.py::test_survivors` also checks that `setup` ran once, that its directory starts with the fixture repository's `.worktrees/detached-mutate-`, and that it ran on no branch (the fixture's `install` target records the directory and `git branch --show-current`). The rest of the test is kept: the report is written and the worktree is gone.
- [x] Test `tests/test_mutate.py::test_failed_setup_keeps_the_worktree`: with a committed `install` target that prints a line and exits 1, the script exits non-zero, stderr names the one worktree under `.worktrees/`, that worktree's `.chitty/check.log` holds the line, and no report is written.
- [x] Regression tests: the rest of `tests/test_mutate.py` passes, and `make check` passes.

## Plan

Add isolated integration tests for detached setup success and failure, verify they fail against the current script, then invoke the adjacent Chitty executable before the cleanup scope. Run formatting, mutation tests and checks, commit, and hand off for review.

## Notes

### 2026-12-04T12:41:41Z able-maroon-crane

Before the fix, both focused tests failed: the setup directory used the old mutate prefix and a failed setup removed its worktree.

### 2026-12-04T12:47:10Z quick-dusky-zander

Reviewed: Detached mutation worktrees meet the criteria.
1: pass - `.venv/bin/pytest tests/test_mutate.py -q` passes; the test on merge-base with branch tests fails because the path uses `mutate-` instead of `detached-mutate-`.
2: pass - The same pytest run passes; the test on merge-base with branch tests fails with `len(worktrees) == 0` after failed setup.
3: pass - `.venv/bin/pytest tests/test_mutate.py -q` (4 passed) and `make check` pass.

## Summary

Mutation testing now creates its detached worktree through the adjacent Chitty executable. Successful runs clean up; failed setup leaves the worktree and check log for diagnosis. Verified mutation tests and make check.

## History

- 2026-12-03T15:33:10Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-RBTG5P
- 2026-12-03T23:30:32Z plan-loop: changed owner
- 2026-12-03T23:30:32Z plan-loop to-plan → planning
- 2026-12-03T23:31:56Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-03T23:31:56Z plan-loop planning → cold-read
- 2026-12-03T23:33:06Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:33:06Z plan-loop cold-read → planning
- 2026-12-03T23:33:11Z plan-loop planning → to-approve
- 2026-12-04T09:04:38Z human: changed owner
- 2026-12-04T09:04:38Z human to-approve → todo
- 2026-12-04T12:38:17Z able-maroon-crane todo → doing
- 2026-12-04T12:40:20Z able-maroon-crane: wrote the plan
- 2026-12-04T12:41:41Z able-maroon-crane: changed notes
- 2026-12-04T12:41:54Z able-maroon-crane: changed summary
- 2026-12-04T12:43:37Z able-maroon-crane doing → review
- 2026-12-04T12:47:10Z quick-dusky-zander: changed notes; ticked acceptance criteria
- 2026-12-04T12:47:10Z quick-dusky-zander review → done
