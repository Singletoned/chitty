---
title: "Runner stopped by a signal: stop its agent's process tree"
status: todo
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-VDFD72
---

## Description

When `chitty run` is interrupted or terminated, its agent can keep running. The next `chitty run` then claims the same ticket and works in the same worktree. This happened to `TASK-10506` on 2026-12-17: the second run broke the first agent's tests.

Checked on 2026-12-21 with an agent that ignores `SIGINT`: it outlives the runner after Ctrl-C and after `SIGTERM`. `_run_agent` in `src/chitty/run.py` stops the process tree only on a timeout, and nothing handles `SIGTERM`. `run_logged` in `src/chitty/commands.py` kills only the direct child, which can leave test processes running.

### Change

`_run_agent` runs every agent session, and `run_logged` runs every `setup`, `check` and landing check. While either has a command running, handle `SIGINT`, `SIGTERM` and `SIGHUP`:

- Stop the command and its descendants with the existing `terminate_process_tree`, then raise `KeyboardInterrupt`. The runner already turns that into `interrupted during <phase>` and exit 130.
- Ignore further signals from the first one until the tree is stopped.
- If `SIGHUP` was already ignored (`nohup`), leave it ignored.
- If either function raises for any other reason while its command runs, such as a failed `git status` in the idle check, stop the tree too.

Python can set handlers only in the main thread. `src/chitty/store.py` also calls `run_logged`, for `format` and `check` when a ticket moves to review. From the CLI those commands get the same handling, and the `KeyboardInterrupt` then goes where Ctrl-C's goes today. The MCP server or web page may make the call in another thread: there, set no handlers and run the command as today.

Restore the earlier handlers when the command ends. At any other time signals act as they do today.

Update the timeout and Ctrl-C text in `docs/plan/next-action-and-runner.md`. The agent stays in the runner's process group, so stop the tree, not the group.

### Out of scope

- The `--loop` parent, `SIGKILL` and planning sessions, which have their own tickets.
- Descendants whose parent has already exited, which the process table no longer links to the agent.
- Stopping the process trees of the `error_source` and triage commands.

No property test: the three signals are a fixed set, each tested directly.

## Acceptance Criteria

- [ ] Each of `SIGINT`, `SIGTERM` and `SIGHUP`, sent only to the `chitty run` process while an agent that ignores `SIGINT` and its child are running, makes the run exit 130 with `interrupted during agent` and call `error_reporter` with the phase `agent`, with neither process alive afterwards: `tests/test_run_interrupt.py::test_signal_stops_agent_tree`.
- [ ] Each of the three signals during the `check` command, and `SIGTERM` during `setup`, exits 130 with `interrupted during <phase>`, with the command and its child both gone: `tests/test_run_interrupt.py::test_signal_stops_command_tree`.
- [ ] No agent or child is left running after a second `SIGTERM` while the runner stops an agent and child that both ignore `SIGTERM` (`tests/test_run_interrupt.py::test_second_signal_still_stops_agent`), or after the idle check raises (`tests/test_run_interrupt.py::test_idle_check_error_stops_agent`).
- [ ] Regression tests: a run started with `SIGHUP` ignored carries on to a normal finish after `SIGHUP`: `tests/test_run_interrupt.py::test_ignored_hangup_stays_ignored`.
- [ ] Regression tests: after `_run_agent` and `run_logged` return, and after they raise, the handlers for the three signals are the ones set before the call: `tests/test_run_interrupt.py::test_signal_handlers_are_restored`. `run_logged` still runs a command when called outside the main thread: `tests/test_run_interrupt.py::test_run_logged_works_in_a_thread`.

## Notes

### 2026-12-22T10:41:22Z vivid-hazel-yellowhammer

Triaged the 10:38 UTC review preflight failure in `.worktrees/task-10594/.chitty/check.log`: the only failing test was `tests/test_run_lock.py::test_wait_for_timeout_kills_and_reports_running_process` (2340 passed, plus 791 subtests). The test reduced `WAIT_SECONDS` to 0.1 to force a readiness timeout, but the helper reused that budget for `communicate()` after killing the child and raised `subprocess.TimeoutExpired` before reporting diagnostics. This helper is unchanged by the signal-handling branch. The separate fix and deterministic regression are tracked in `TASK-10617` (Give run-lock tests a separate subprocess cleanup timeout). Retry the review check after that fix lands.

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:34Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:34Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-VDFD72
- 2026-12-21T21:23:08Z plan-loop to-plan → planning
- 2026-12-21T21:26:28Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T21:26:33Z plan-loop planning → cold-read
- 2026-12-21T21:27:01Z plan-loop: cold read
- 2026-12-21T21:27:03Z plan-loop cold-read → planning
- 2026-12-21T21:27:30Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:27:36Z plan-loop planning → cold-read
- 2026-12-21T21:28:03Z plan-loop: cold read
- 2026-12-21T21:28:05Z plan-loop cold-read → planning
- 2026-12-21T21:28:21Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:28:23Z plan-loop planning → cold-read
- 2026-12-21T21:28:49Z plan-loop: cold read
- 2026-12-21T21:28:50Z plan-loop cold-read → planning
- 2026-12-21T21:29:03Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:30:39Z plan-loop planning → cold-read
- 2026-12-21T21:37:09Z plan-loop: cold read
- 2026-12-21T21:37:12Z plan-loop cold-read → planning
- 2026-12-21T21:37:32Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:37:39Z plan-loop planning → cold-read
- 2026-12-21T21:38:08Z plan-loop: cold read
- 2026-12-21T21:38:10Z plan-loop cold-read → planning
- 2026-12-21T21:38:57Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:38:58Z plan-loop planning → cold-read
- 2026-12-21T21:39:25Z plan-loop: cold read
- 2026-12-21T21:39:26Z plan-loop cold-read → planning
- 2026-12-21T21:39:34Z plan-loop: changed description
- 2026-12-21T21:39:37Z plan-loop planning → cold-read
- 2026-12-21T21:40:07Z plan-loop: cold read
- 2026-12-21T21:40:08Z plan-loop cold-read → planning
- 2026-12-21T21:40:21Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:40:24Z plan-loop planning → cold-read
- 2026-12-21T21:40:45Z plan-loop: cold read
- 2026-12-21T21:40:46Z plan-loop cold-read → planning
- 2026-12-21T21:42:42Z plan-loop planning → to-approve
- 2026-12-21T23:21:34Z human to-approve → todo
- 2026-12-22T10:41:22Z vivid-hazel-yellowhammer: changed notes
