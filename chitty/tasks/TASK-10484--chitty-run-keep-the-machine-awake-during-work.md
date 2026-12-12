---
title: '`chitty run`: keep the machine awake during work'
status: done
labels:
  - epic:TASK-10153
priority: high
created: 2026-12-12
moved_from: TASK-YBPRNP
---

## Description

On 2026-12-11 in circuitry, the Mac went to idle sleep during a `chitty run --loop` session. Docker froze, the agent blamed the ticket for a Docker fault and blocked it, and a second ticket was left in `doing`.

Change: while a `chitty run` attempt has real work, it holds a sleep inhibitor; an attempt that finds no ticket never starts one. Hold it from successful ticket selection through the end of `_run_ticket` (in `run` in `src/chitty/run.py`, the `ExitStack` that already holds the ticket lock).

Choose the inhibitor by which tool is on `PATH`, not by operating system, so the same code works on a Mac, a Linux desktop and a container:

- `caffeinate` found: `caffeinate -i -w <pid>`.
- else `systemd-inhibit` found: `systemd-inhibit --what=idle:sleep --who=chitty --why=<reason> tail --pid=<pid> -f /dev/null`.
- neither (a container or CI): no inhibitor, and no message.

`<pid>` is the `chitty run` process, so the inhibitor also ends if `chitty run` is killed. On leaving the work, terminate the inhibitor and wait for it. Chitty does not check whether a started inhibitor succeeded: its stderr reaches the terminal, and its exit does not stop the run. A found tool that cannot be started raises as usual.

Surfaces, in `src/chitty/run.py`: pure `inhibitor_command(found: Callable[[str], bool], pid: int) -> list[str] | None`, and a context manager `keep_awake()` that starts and stops it.

Out of scope: pending landings, triage and preflight before selection; `--mode plan` sessions (TASK-10491); spotting "machine slept" in check output; lid-close sleep.

## Acceptance Criteria

- [ ] Property test `tests/test_run_keep_awake.py::test_inhibitor_command` (Hypothesis): for any positive pid and any combination of `caffeinate` and `systemd-inhibit` being found, `inhibitor_command` returns the `caffeinate` command when it is found, else the `systemd-inhibit` command when that is found, else `None`; each command includes the pid.
- [ ] Test `tests/test_run_keep_awake.py::test_keep_awake_starts_and_stops`, on any platform, with `inhibitor_command` replaced: returning a long-running command (for example `sleep 60`), the process runs inside `keep_awake()` and has exited after it; returning a command that exits at once with an error (`false`), the block still completes without error; returning a missing executable, entering `keep_awake()` raises; returning `None`, nothing starts.
- [ ] Test `tests/test_run_keep_awake.py::test_run_keeps_awake_only_with_work` replaces `keep_awake` as used by `chitty.run` with a recorder: `run` in a repository with no tickets enters it zero times; `run` with one `todo` ticket and a fake agent enters it once, and the recorded entry spans the agent session.

## Plan

Implement PATH-based inhibitor selection and a subprocess context manager; enter it in the selected-ticket ExitStack, then cover selection, lifecycle, and real runner integration with focused tests.

## Notes

### 2026-12-12T17:42:57Z able-jade-stoat

Before implementation, .venv/bin/pytest -q tests/test_run_keep_awake.py failed all three tests because the inhibitor functions did not exist.

### 2026-12-12T17:52:50Z rosy-zinc-heron

Reviewed: Focused tests and make check pass. Copied the tests to a detached merge-base worktree and ran pytest with PYTHONPATH pointing to its src; all three failed there, then passed on the branch.
1: pass - test_inhibitor_command passes; at merge base it failed with missing inhibitor_command.
2: pass - test_keep_awake_starts_and_stops passes; at merge base it failed with missing inhibitor_command.
3: pass - test_run_keeps_awake_only_with_work passes; at merge base it failed with missing keep_awake.

## Summary

Ticket attempts inhibit idle sleep after selection using caffeinate or systemd-inhibit when available; the inhibitor is stopped and reaped afterward. Added property, process lifecycle, and real runner integration tests. Focused tests and make check pass; tests failed before implementation.

## History

- 2026-12-12T11:17:55Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:55Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:13Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:13Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-YBPRNP
- 2026-12-12T11:37:55Z plan-loop: changed owner
- 2026-12-12T11:37:55Z plan-loop to-plan → planning
- 2026-12-12T11:38:41Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:38:47Z plan-loop planning → cold-read
- 2026-12-12T11:39:09Z plan-loop: cold read
- 2026-12-12T11:39:10Z plan-loop cold-read → planning
- 2026-12-12T11:39:26Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:39:28Z plan-loop planning → cold-read
- 2026-12-12T11:39:47Z plan-loop: cold read
- 2026-12-12T11:39:48Z plan-loop cold-read → planning
- 2026-12-12T11:39:54Z plan-loop: changed acceptance criteria
- 2026-12-12T11:39:54Z plan-loop planning → to-approve
- 2026-12-12T11:50:05Z plucky-zinc-wren: changed notes
- 2026-12-12T11:50:05Z plucky-zinc-wren to-approve → to-plan
- 2026-12-12T11:50:07Z plucky-zinc-wren to-plan → planning
- 2026-12-12T11:50:28Z plucky-zinc-wren: replaced notes; changed title, description
- 2026-12-12T11:50:30Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:50:59Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:51:19Z plucky-zinc-wren: cold read
- 2026-12-12T11:51:19Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:51:36Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:51:37Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:51:40Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:51:57Z plucky-zinc-wren: cold read
- 2026-12-12T11:51:58Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:52:22Z plucky-zinc-wren planning → todo
- 2026-12-12T11:57:45Z plucky-zinc-wren todo → planning
- 2026-12-12T11:57:58Z plucky-zinc-wren: changed title, description, acceptance criteria
- 2026-12-12T11:58:03Z plucky-zinc-wren: changed description
- 2026-12-12T11:58:06Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:58:30Z plucky-zinc-wren: cold read
- 2026-12-12T11:58:31Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:58:38Z plucky-zinc-wren: changed description
- 2026-12-12T11:58:40Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:58:58Z plucky-zinc-wren: cold read
- 2026-12-12T11:58:59Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:59:04Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:59:05Z plucky-zinc-wren planning → todo
- 2026-12-12T17:05:47Z lively-bronze-quail: changed owner
- 2026-12-12T17:39:48Z able-jade-stoat todo → doing
- 2026-12-12T17:42:11Z able-jade-stoat: ran work with agent_command
- 2026-12-12T17:42:22Z able-jade-stoat: wrote the plan
- 2026-12-12T17:42:57Z able-jade-stoat: changed notes
- 2026-12-12T17:44:04Z able-jade-stoat: changed summary
- 2026-12-12T17:48:19Z able-jade-stoat: changed owner
- 2026-12-12T17:48:19Z able-jade-stoat doing → review
- 2026-12-12T17:51:34Z rosy-zinc-heron: ran review with agent_command
- 2026-12-12T17:52:50Z rosy-zinc-heron: changed notes
- 2026-12-12T17:52:50Z rosy-zinc-heron review → done
