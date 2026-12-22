---
title: 'Removed directory: say so instead of a traceback'
status: done
labels:
  - bug
priority: medium
created: 2026-12-21
moved_from: TASK-S2BQKZ
---

## Description

`chitty land` normally removes the worktree it was run in, so a shell that was there is left in a directory that no longer exists. The next `chitty` command run from that shell, for example `chitty suggest`, `chitty list` or `chitty --help`, fails with a long traceback ending in `FileNotFoundError: [Errno 2] No such file or directory`. It does not say which file or directory is missing.

Change: before running any command, `main` in `src/chitty/cli.py` checks that the current directory exists. If it does not, `chitty` prints one line on stderr and exits with status 1:

`Error: the current directory no longer exists; change to another directory and run the command again`

The check covers every command, including `chitty --version`, which works from a removed directory today. One rule is simpler than a list of exceptions.

Out of scope:

- Any other `FileNotFoundError`. The check looks only at the current directory, before the command starts; it does not catch errors from commands.
- A directory that disappears while a command runs, as in `chitty land` itself, which must still succeed.

No property test: there is one condition and one fixed message, seen only by running a real process.

## Acceptance Criteria

- [x] New test `tests/test_cli.py::test_removed_current_directory`: running the installed `chitty` as a process from a directory that has been removed, with `list`, `suggest` (valid arguments), `--help` and `--version`, exits 1 each time with exactly the line above on stderr and nothing on stdout.
- [x] Regression tests: a new test `tests/test_land.py::test_land_process_removes_own_directory` runs the installed `chitty land` as a process inside a `plan/` worktree; it exits 0, prints the `landed` line and removes the worktree.

## Plan

Add subprocess tests for a removed working directory and for landing from a worktree; check os.getcwd before invoking Click and report only that startup failure. Run the new test before and after the fix, then format and verify.

## Notes

### 2026-12-22T03:46:26Z vivid-umber-falcon

Before the fix, the removed-directory subprocess test failed for all four commands: list and suggest produced warnings and tracebacks, help a traceback, and version exited 0. The land subprocess regression passed.

### 2026-12-22T03:53:39Z vivid-umber-falcon

Full test suite passed 2318 tests but coverage floor failed (94.20% vs 94.22%): subprocess execution is not included in coverage. Added an in-process test using a real removed directory to cover the startup branch.

### 2026-12-22T04:05:33Z vivid-umber-falcon

The first review transition check was interrupted by the command timeout after five minutes, before the full suite completed; restarting the transition with a longer timeout.

### 2026-12-22T04:26:41Z rosy-zinc-marten

Reviewed:
1: pass - .venv/bin/pytest tests/test_cli.py::test_removed_current_directory -q passed all four cases. With PYTHONPATH pointing at a detached merge-base checkout, the same test failed all four: list and suggest emitted warnings and tracebacks, help emitted a traceback, and version exited 0.
2: pass - .venv/bin/pytest tests/test_land.py::test_land_process_removes_own_directory -q passed. make check passed.

## Summary

Check the current directory before invoking Click and report a single actionable error if it was removed. Subprocess tests cover list, suggest, help, version and landing from the removed worktree; make check and make test pass (2319 tests).

## History

- 2026-12-21T22:03:27Z plan-loop → planning
- 2026-12-21T22:03:33Z plan-loop planning → cold-read
- 2026-12-21T22:04:01Z plan-loop: cold read
- 2026-12-21T22:04:05Z plan-loop cold-read → planning
- 2026-12-21T22:04:29Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:04:32Z plan-loop: changed acceptance criteria
- 2026-12-21T22:04:35Z plan-loop planning → cold-read
- 2026-12-21T22:05:17Z plan-loop: cold read
- 2026-12-21T22:05:19Z plan-loop cold-read → planning
- 2026-12-21T22:05:38Z plan-loop: changed description
- 2026-12-21T22:06:13Z plan-loop planning → to-approve
- 2026-12-21T22:06:20Z plan-loop: renumbered from TASK-S2BQKZ
- 2026-12-21T23:25:55Z human to-approve → todo
- 2026-12-22T03:34:56Z vivid-umber-falcon todo → doing
- 2026-12-22T03:45:33Z vivid-umber-falcon: ran work with agent_command
- 2026-12-22T03:45:50Z vivid-umber-falcon: wrote the plan
- 2026-12-22T03:46:26Z vivid-umber-falcon: changed notes
- 2026-12-22T03:53:39Z vivid-umber-falcon: changed notes
- 2026-12-22T04:00:17Z vivid-umber-falcon: changed summary; ticked acceptance criteria
- 2026-12-22T04:05:33Z vivid-umber-falcon: changed notes
- 2026-12-22T04:12:56Z vivid-umber-falcon: changed owner
- 2026-12-22T04:12:56Z vivid-umber-falcon doing → review
- 2026-12-22T04:25:39Z rosy-zinc-marten: ran review with agent_command
- 2026-12-22T04:26:41Z rosy-zinc-marten: changed notes
- 2026-12-22T04:26:41Z rosy-zinc-marten review → done
