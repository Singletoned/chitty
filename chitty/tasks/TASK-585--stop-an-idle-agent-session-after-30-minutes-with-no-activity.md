---
title: Stop an idle agent session after 30 minutes with no activity
status: done
labels:
  - epic:TASK-10153
  - needs-minor
created: 2026-11-22
---

## Description

A stalled agent session holds `chitty run` for the full `agent_timeout` (7200 seconds). On 2026-11-22 a Pi session on TASK-334 made one tool call and then nothing. The run log stayed empty, because `pi -p` prints only when it exits, so the runner waited two hours.

The person decided (2026-12-05) that activity is any of: the run log grew, the worktree `HEAD` changed, or the worktree changed as `git status` shows it. After `agent_idle_timeout` seconds (default 1800, `0` turns it off) with none, stop the session.

- `src/chitty/config.py`: add `DEFAULT_AGENT_IDLE_TIMEOUT = 1800` and an `agent_idle_timeout` field like `agent_timeout` (`ge=0`), next to it in `CONFIG_LAYOUT`. Like `agent_timeout`, it gets no `RUNNER_SETTING_LINES` entry. Add it to `tests/config_strategies.py` and the commented settings in `docs/plan/config.md`.
- `src/chitty/run.py`: add a pure function `session_stop(elapsed, idle, timeout, idle_timeout)`, returning `"timed out"`, `"idle"` or `None` as criterion 1 states; a timeout wins.
- `_run_agent` gains a required `idle_timeout` parameter. Take a baseline snapshot, then loop: `process.wait` for `AGENT_POLL_SECONDS` (a module constant, 5, read at call time so tests can patch it), take a new snapshot, and call `session_stop`. A snapshot is the log file size, `git.ref_commit(cwd, "HEAD")`, and `git status --porcelain --untracked-files=all` output with each listed path's modification time (`None` if missing). Any change from the last snapshot is activity; ignored files do not count. On `"idle"`, end the process tree with `terminate_process_tree` and set `result.stderr = b"idle"`, as a timeout sets `b"timed out"`.
- `_run_session` passes `repo.config.agent_idle_timeout`. On `b"idle"` it raises `ChittyError(f"agent made no progress for {agent_idle_timeout} seconds (no output, commit or worktree change):\n{output}")`, using the configured value. It is handled like a timeout: the ticket goes to `error` with that note.
- `docs/plan/next-action-and-runner.md`: describe `agent_idle_timeout` beside `agent_timeout`.

The limit applies to every session `_run_session` starts. Reviews and long test runs write nothing to the worktree, hence the generous default.

Out of scope: retrying, asking the agent why it stopped (TASK-657), streaming agent events, and agent-specific signals such as Pi session files.

## Acceptance Criteria

- [ ] New property test `tests/test_run_timeout.py::test_session_stop_follows_timeout_then_idle_limit` (Hypothesis): for non-negative integers `elapsed`, `idle`, `timeout` and `idle_timeout`, `session_stop` returns `"timed out"` exactly when `timeout` is non-zero and `elapsed >= timeout`; otherwise `"idle"` exactly when `idle_timeout` is non-zero and `idle >= idle_timeout`; otherwise `None`.
- [ ] New test `tests/test_run_timeout.py::test_idle_agent_is_stopped_and_ticket_errors`: like `test_run_timeout_records_usage_and_exits_one`, but with `agent_timeout = 60`, `agent_idle_timeout = 2` and `AGENT_POLL_SECONDS` patched to a fraction of a second. `chitty run --mode work` prints `TASK-1: doing → error` within 20 seconds; `chitty show TASK-1` contains `agent made no progress for 2 seconds` and the agent's marker output; neither the agent nor its child is still running.
- [ ] New test `tests/test_run_timeout.py::test_agent_changing_worktree_is_not_idle`: call `_run_agent` directly, as `test_timeout_terminates_agent_and_child_but_preserves_process_group` does, with `cwd` a fresh Git repository, `timeout=60`, `idle_timeout=2` and `AGENT_POLL_SECONDS` patched to a fraction of a second. The agent rewrites an untracked file in `cwd` every half second for 5 seconds, then exits 0. The result has return code 0 and `stderr` is not `b"idle"`.
- [ ] New test `tests/test_config.py::test_agent_idle_timeout_defaults_to_1800_and_requires_nonnegative_integer`: with no setting, `agent_idle_timeout` is 1800; `0` loads as 0; `-5` and `"10"` fail with a configuration error naming `agent_idle_timeout`.
- [ ] Regression tests: every existing test in `tests/test_run_timeout.py`, `tests/test_review_rebase_session.py` and `tests/test_property_run_outcome.py`. Existing direct `_run_agent` calls may add `idle_timeout=0`; nothing else in them changes.

## Plan

Add idle timeout configuration and snapshot-based polling to agent sessions; test timeout precedence, inactivity termination, worktree activity and configuration, then run regression checks.

## Notes

### 2026-12-06T15:15:06Z upbeat-violet-jay

Before implementation, the new timeout property and configuration tests failed because session_stop and agent_idle_timeout did not exist. Decided: disabled idle timeout skips snapshots, because no activity tracking is needed and direct agent calls can run outside Git.

### 2026-12-06T15:22:00Z open-jade-badger

Reviewed: implementation and complete diff checked; make check passed.
1: pass - property test passes; on merge-base it fails importing session_stop.
2: pass - integration test passes; on merge-base it fails because AGENT_POLL_SECONDS is absent.
3: pass - worktree activity test passes; on merge-base it fails because AGENT_POLL_SECONDS is absent.
4: pass - configuration test passes; on merge-base it fails because agent_idle_timeout is absent.
5: pass - pytest on tests/test_run_timeout.py, tests/test_review_rebase_session.py and tests/test_property_run_outcome.py passed; existing direct calls only add idle_timeout.

## Summary

Added configurable idle-session termination with log, HEAD and worktree activity tracking; process-tree cleanup and error reporting retain agent output. Added property, configuration, integration and activity tests. make check and make test pass.

## History

- 2026-11-22T13:57:51Z friendly-jade-stoat → backlog
- 2026-11-22T13:57:51Z friendly-jade-stoat: changed notes
- 2026-11-24T22:39:36Z zesty-coral-newt: changed notes
- 2026-11-30T20:29:55Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:41Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:43Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:41:10Z plan-loop: changed owner
- 2026-12-02T14:41:10Z plan-loop to-plan → planning
- 2026-12-05T23:28:19Z plan-loop: replaced notes; changed title, labels, description
- 2026-12-05T23:28:35Z plan-loop: changed acceptance criteria
- 2026-12-05T23:28:35Z plan-loop planning → cold-read
- 2026-12-05T23:30:13Z plan-loop: changed description, acceptance criteria
- 2026-12-05T23:30:23Z plan-loop: changed acceptance criteria
- 2026-12-05T23:30:23Z plan-loop cold-read → planning
- 2026-12-05T23:30:32Z plan-loop planning → to-approve
- 2026-12-06T14:53:29Z human: changed owner
- 2026-12-06T14:53:29Z human to-approve → todo
- 2026-12-06T15:07:52Z upbeat-violet-jay todo → doing
- 2026-12-06T15:10:15Z upbeat-violet-jay: wrote the plan
- 2026-12-06T15:15:06Z upbeat-violet-jay: changed notes, summary
- 2026-12-06T15:17:04Z upbeat-violet-jay: changed owner
- 2026-12-06T15:17:04Z upbeat-violet-jay doing → review
- 2026-12-06T15:22:00Z open-jade-badger: changed notes
- 2026-12-06T15:22:00Z open-jade-badger review → done
