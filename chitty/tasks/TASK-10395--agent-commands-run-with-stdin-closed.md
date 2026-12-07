---
title: 'Agent commands: run with stdin closed'
status: done
created: 2026-12-07
moved_from: TASK-CNE95Y
---

## Description

Chitty starts agents without setting `stdin`, so they inherit Chitty's own. When Chitty runs from an agent's shell (for example a Claude Code Bash tool), that stdin is an open pipe, and `pi -p` waits on it forever: in tiro a `pi -p` call hung for over an hour, and finished in 6 seconds with `</dev/null`.

Pass `stdin=subprocess.DEVNULL` where Chitty starts a non-interactive agent, as `src/chitty/commands.py` already does for its child:

- `cold_read` in `src/chitty/run.py` (the `cold_read_command`);
- `_triage` in `src/chitty/run.py`;
- `_run_agent` in `src/chitty/run.py` (`subprocess.Popen` for work, review and repair sessions);
- the plan loop's `start` and `resume` commands in `src/chitty/planning.py` (configured with `-p {prompt}`).

This reverses `tests/test_next.py::test_run_inherits_stdin` (2026-11-03), which kept stdin so an agent could read input interactively. `_run_agent` already sends the agent's output to a log, so no interactive agent works there. Delete that test.

Out of scope: the plan loop's `join` command, which attaches a terminal and keeps stdin; the error reporter; `git` calls.

## Acceptance Criteria

- [x] New tests show the child's stdin is the null device, with the agent being a small script that writes whether `os.fstat(0)` matches `os.stat(os.devnull)` (same `st_rdev`, or same `st_dev` and `st_ino`) to a file, and Chitty run as a subprocess with `stdin=subprocess.PIPE` left open so the inherited stdin is a pipe without the change: `tests/test_cold_read_command.py::test_reader_stdin_is_closed` for `chitty cold-read`, and `tests/test_next.py::test_run_agent_stdin_is_closed` for a `chitty run --mode work` session. Both fail today because the child sees the pipe. No property: fixed process wiring with no pure core.
- [x] New tests show the child's stdin is the null device. The agent is a small script that writes whether `os.fstat(0).st_rdev == os.stat(os.devnull).st_rdev` to a file. Chitty runs through `subprocess.Popen(..., stdin=subprocess.PIPE)` with the pipe left open until it exits (not `communicate()`, which closes it), so without the change the child inherits a pipe. Tests: `tests/test_cold_read_command.py::test_reader_stdin_is_closed` for `chitty cold-read`, and `tests/test_next.py::test_run_agent_stdin_is_closed`, replacing `test_run_inherits_stdin` and reusing its setup, for `chitty run`. Both fail today because the child sees the pipe. No property: fixed process wiring with no pure core.

## Plan

Add subprocess tests with an open parent stdin pipe, confirm they fail, then detach stdin for non-interactive cold-read, triage, runner and planning agents. Keep join interactive; run formatting and checks.

## Notes

### 2026-12-07T21:40:27Z kind-ochre-toad

Suggestion origin: tiro

### 2026-12-07T23:03:19Z jolly-silver-eel

Both new subprocess tests fail against the original code: each agent reports False for stdin matching the null device.

### 2026-12-07T23:14:04Z tidy-violet-stoat

Reviewed: Non-interactive agent stdin is detached; planning join remains unchanged. make check and make test passed (1795 tests).
1: pass - Both requested tests pass; running them in a detached HEAD worktree with src/chitty/run.py and planning.py restored to the merge base produced two failures, each reporting False instead of True.
2: pass - The tests use Popen with an open stdin pipe and compare st_rdev; the old interactive test is replaced. The same detached-worktree pytest run failed both tests without the fix.

## Summary

Non-interactive cold-read, triage, runner and planning agents now receive null stdin; interactive join is unchanged. Both new open-pipe subprocess tests failed before the fix and pass afterward. make check and make test pass.

## History

- 2026-12-07T21:40:27Z kind-ochre-toad → backlog
- 2026-12-07T21:40:27Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-CNE95Y
- 2026-12-07T22:28:26Z kind-ochre-toad backlog → planning
- 2026-12-07T22:28:28Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:28:31Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:29:48Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:29:51Z kind-ochre-toad: changed description, acceptance criteria
- 2026-12-07T22:29:55Z kind-ochre-toad planning → todo
- 2026-12-07T23:00:31Z jolly-silver-eel todo → doing
- 2026-12-07T23:02:50Z jolly-silver-eel: wrote the plan
- 2026-12-07T23:03:19Z jolly-silver-eel: changed notes
- 2026-12-07T23:06:06Z jolly-silver-eel: changed summary
- 2026-12-07T23:08:12Z jolly-silver-eel: changed owner
- 2026-12-07T23:08:12Z jolly-silver-eel doing → review
- 2026-12-07T23:14:04Z tidy-violet-stoat: changed notes; ticked acceptance criteria
- 2026-12-07T23:14:04Z tidy-violet-stoat review → done
