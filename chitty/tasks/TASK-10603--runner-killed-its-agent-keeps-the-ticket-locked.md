---
title: 'Runner killed: its agent keeps the ticket locked'
status: done
labels:
  - bug
priority: high
depends_on:
  - TASK-10594
created: 2026-12-21
moved_from: TASK-V496DD
---

## Description

If `chitty run` is killed outright (`SIGKILL`), its agent keeps running but the ticket's lock is released. The next `chitty run` then claims the ticket and works in the same worktree as the old agent. No signal handler can prevent this.

The lock is a `flock` on a file descriptor that `run_lock` in `src/chitty/locks.py` keeps from the agent. A `flock` lasts until every process holding the descriptor closes it, so an agent that inherits it keeps the ticket locked. Checked on 2026-12-21: this works through the `uv run` wrapper in `agent_command`, and an explicit `LOCK_UN` still frees the lock while another process has the descriptor open.

### Change

- `_run_agent` in `src/chitty/run.py` passes the run lock's descriptor to the process it starts. Other commands the runner starts already do not, and that stays so.
- If the runner dies, the ticket stays locked while the started process, or any descendant holding the descriptor, is alive. Existing lock checks see an ordinary held lock and need no change.
- If the runner survives, it always releases the lock explicitly when the run ends. `TASK-10594` makes the runner stop its agent before this point if a signal or an error ends the session. A background process left behind by an agent that has finished then does not keep the ticket locked, as today.

Update the comment in `run_lock` and the text at the top of `src/chitty/locks.py`, which say the agent cannot keep the lock.

### Out of scope

- Stopping the agent, which `TASK-10594` does for signals the runner can catch.
- The planning session lock, which is separate.
- Agent commands whose wrapper exits early or closes the descriptor. A wrapper that waits for its agent, such as `uv run`, holds the lock itself.
- Showing which process the surviving agent is. The refusal still names the dead runner's PID.

No property test: this is process and kernel lock behaviour, with no pure logic.

## Acceptance Criteria

- [x] With an agent that has a child process holding the inherited descriptor: after `SIGKILL` to the runner, `chitty run --ticket <ID>` refuses the ticket as already being run. It still refuses after the agent exits, and the ticket is unlocked once the child exits: `tests/test_run_lock.py::test_agent_keeps_lock_after_runner_is_killed`.
- [x] Regression tests: a run leaves the ticket unlocked although its agent left behind a background process that holds the descriptor, both when the agent succeeds and when it exits with an error: `tests/test_run_lock.py::test_background_process_does_not_keep_lock`.

## Plan

Expose the scoped ticket lock descriptor to agent launches, explicitly unlock on normal scope exit, and add real-process tests for runner death and surviving background children. Verify the new failure against the unfixed code, then run formatting, checks and tests.

## Notes

### 2026-12-22T15:30:34Z honest-russet-yellowhammer

Before the fix, test_agent_keeps_lock_after_runner_is_killed failed at is_locked after SIGKILL. The first test attempt hung because an unfixed runner started a second waiting agent; added a direct lock assertion before exercising refusal.

### 2026-12-22T15:49:24Z upbeat-ginger-yellowhammer

Reviewed: Checks and full test suite pass.
1: pass - `make test` passed `tests/test_run_lock.py::test_agent_keeps_lock_after_runner_is_killed`; applying the test to the merge base and running it with pytest failed at `assert is_locked(lock.root, ticket)` (False after SIGKILL).
2: pass - `make test` passed both parametrizations of `tests/test_run_lock.py::test_background_process_does_not_keep_lock`.
`make check` passed; `make test` passed 2375 tests and 791 subtests.

## Summary

Agent sessions inherit the ticket lock, keeping it held after a killed runner; normal and failed runs explicitly unlock despite surviving children. Added real-process lifetime and regression tests.

## History

- 2026-12-21T21:26:30Z plan-loop → planning
- 2026-12-21T21:26:33Z plan-loop planning → cold-read
- 2026-12-21T21:27:06Z plan-loop: cold read
- 2026-12-21T21:27:07Z plan-loop cold-read → planning
- 2026-12-21T21:27:34Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:27:36Z plan-loop planning → cold-read
- 2026-12-21T21:28:03Z plan-loop: cold read
- 2026-12-21T21:28:07Z plan-loop cold-read → planning
- 2026-12-21T21:28:22Z plan-loop: changed description
- 2026-12-21T21:28:23Z plan-loop planning → cold-read
- 2026-12-21T21:28:47Z plan-loop: cold read
- 2026-12-21T21:28:48Z plan-loop cold-read → planning
- 2026-12-21T21:29:04Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-21T21:30:39Z plan-loop planning → cold-read
- 2026-12-21T21:37:07Z plan-loop: cold read
- 2026-12-21T21:37:09Z plan-loop cold-read → planning
- 2026-12-21T21:37:34Z plan-loop: changed description
- 2026-12-21T21:37:39Z plan-loop planning → cold-read
- 2026-12-21T21:38:29Z plan-loop: cold read
- 2026-12-21T21:38:31Z plan-loop cold-read → planning
- 2026-12-21T21:38:44Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:38:58Z plan-loop planning → cold-read
- 2026-12-21T21:39:21Z plan-loop: cold read
- 2026-12-21T21:39:22Z plan-loop cold-read → planning
- 2026-12-21T21:39:35Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:39:37Z plan-loop planning → cold-read
- 2026-12-21T21:40:02Z plan-loop: cold read
- 2026-12-21T21:40:03Z plan-loop cold-read → planning
- 2026-12-21T21:40:22Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:40:24Z plan-loop planning → cold-read
- 2026-12-21T21:40:48Z plan-loop: cold read
- 2026-12-21T21:40:49Z plan-loop cold-read → planning
- 2026-12-21T21:40:55Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:40:57Z plan-loop planning → cold-read
- 2026-12-21T21:41:43Z plan-loop: cold read
- 2026-12-21T21:41:44Z plan-loop cold-read → planning
- 2026-12-21T21:41:52Z plan-loop: changed description
- 2026-12-21T21:41:54Z plan-loop planning → cold-read
- 2026-12-21T21:42:15Z plan-loop: cold read
- 2026-12-21T21:42:17Z plan-loop cold-read → planning
- 2026-12-21T21:42:45Z plan-loop planning → to-approve
- 2026-12-21T21:42:51Z plan-loop: renumbered from TASK-V496DD
- 2026-12-21T23:22:13Z human to-approve → todo
- 2026-12-22T14:54:00Z honest-russet-yellowhammer todo → doing
- 2026-12-22T15:20:59Z honest-russet-yellowhammer: ran work with agent_command
- 2026-12-22T15:21:43Z honest-russet-yellowhammer: wrote the plan
- 2026-12-22T15:30:34Z honest-russet-yellowhammer: changed notes
- 2026-12-22T15:36:09Z honest-russet-yellowhammer: changed summary
- 2026-12-22T15:39:15Z honest-russet-yellowhammer: changed owner
- 2026-12-22T15:39:15Z honest-russet-yellowhammer doing → review
- 2026-12-22T15:45:40Z upbeat-ginger-yellowhammer: ran review with agent_command
- 2026-12-22T15:49:24Z upbeat-ginger-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-22T15:49:24Z upbeat-ginger-yellowhammer review → done
