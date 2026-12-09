---
title: 'Call log: no warning after `land` removes worktree'
status: todo
created: 2026-12-09
moved_from: TASK-MWZPBR
---

## Description

After `chitty land` in a plan worktree, Chitty prints `warning: cannot write call log: [Errno 2] No such file or directory`. Landing removes the worktree that is the process's current directory. Afterwards, `record_call` in `src/chitty/call_log.py` calls `Path.cwd()` to find the project, which raises `FileNotFoundError`, so the call is not logged. Seen on plan lands that remove their worktree (all but `plan/loop-` branches) (chitty, echonomicon, 2026-12-08 and 2026-12-09). Agents then investigate a harmless warning.

Change: find the project when the call starts, not when it ends.

- Add `call_project()` to `src/chitty/call_log.py`, holding today's lookup: the `project` of the repository config found from the current directory, or `None` on `ChittyError`. Like `record_call`, it must never change a command's outcome: on any other exception it prints `warning: cannot write call log: <error>` and returns `None`.
- Give `record_call` a required `project: str | None` argument in place of its own lookup.
- In `src/chitty/cli.py` and `src/chitty/mcp.py`, call `call_project()` next to `started = datetime.now(UTC)` and pass its result to `record_call`.

Out of scope: other uses of the current directory after landing.

Regression tests: `tests/test_call_log.py`, `tests/test_cli_call_log.py`, `tests/test_mcp_call_log.py`.

## Acceptance Criteria

- [ ] `tests/test_cli_call_log.py::test_land_records_call_after_removing_worktree`: `chitty land` run from a plan worktree prints no `cannot write call log` warning, and the call log gains a `land` record whose `project` is the repository's project. The test restores the process's current directory afterwards.
- [ ] `tests/test_mcp_call_log.py::test_mcp_records_project_from_call_start`: an MCP tool call during which the current directory is removed records the project of the directory the call started in, with no warning.
- [ ] `tests/test_call_log.py::test_call_project_failure_warns`: when the project lookup raises an exception other than `ChittyError`, `call_project()` returns `None` and prints one `warning: cannot write call log: ` line.

## History

- 2026-12-09T21:18:43Z quick-white-gannet → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-MWZPBR
- 2026-12-09T21:25:00Z quick-white-gannet to-plan → planning
- 2026-12-09T21:25:23Z quick-white-gannet: changed title, description, acceptance criteria
- 2026-12-09T21:25:27Z quick-white-gannet planning → cold-read
- 2026-12-09T21:25:58Z quick-white-gannet: cold read
- 2026-12-09T21:26:00Z quick-white-gannet cold-read → planning
- 2026-12-09T21:26:15Z quick-white-gannet: changed description, acceptance criteria
- 2026-12-09T21:26:17Z quick-white-gannet planning → cold-read
- 2026-12-09T21:26:39Z quick-white-gannet: cold read
- 2026-12-09T21:26:41Z quick-white-gannet cold-read → planning
- 2026-12-09T21:26:46Z quick-white-gannet: replaced notes
- 2026-12-09T21:26:46Z quick-white-gannet planning → todo
