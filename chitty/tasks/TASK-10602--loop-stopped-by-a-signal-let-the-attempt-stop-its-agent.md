---
title: 'Loop stopped by a signal: let the attempt stop its agent'
status: todo
labels:
  - bug
priority: high
depends_on:
  - TASK-10594
created: 2026-12-21
moved_from: TASK-PSN3MV
---

## Description

Stopping `chitty run --loop` can leave its agent running in the ticket's worktree. Checked on 2026-12-21:

- Ctrl-C: `run_loop` in `src/chitty/run.py` starts each attempt with `subprocess.run`, which kills the attempt with `SIGKILL` about 0.25 seconds after the interrupt. The attempt has no time to stop its agent.
- `SIGTERM` to the loop: the loop exits, and the attempt and its agent carry on.

`TASK-10594` makes a single attempt stop its agent on `SIGINT`, `SIGTERM` or `SIGHUP`, and makes repeated signals safe.

### Change

When the `--loop` or `--forever` process gets `SIGINT`, `SIGTERM` or `SIGHUP`:

- While an attempt is running, send the attempt `SIGTERM`, wait for it to exit without killing it, then exit 130. Pass on any further signal the same way. After Ctrl-C the attempt has usually had `SIGINT` too, which is harmless.
- At any other time, such as the pause between attempts, exit 130 at once, as Ctrl-C does today.
- If `SIGHUP` was already ignored when Chitty started (`nohup`), leave it ignored.

An attempt that is running a planning session still leaves its agent behind; `TASK-10605` covers planning.

Update the `--loop` section of `docs/plan/next-action-and-runner.md`.

No property test: the three signals are a fixed set, each tested directly.

## Acceptance Criteria

- [ ] Each of `SIGINT`, `SIGTERM` and `SIGHUP`, sent only to the loop process while an agent that ignores `SIGINT` is running, makes the loop exit 130, with the attempt and the agent both gone by then: `tests/test_run_loop.py::test_signal_stops_attempt_and_agent`.
- [ ] `SIGINT` sent to the whole process group, as Ctrl-C does, gives the same result: `tests/test_run_loop.py::test_ctrl_c_stops_attempt_and_agent`.
- [ ] Each of `SIGINT`, `SIGTERM` and `SIGHUP` during the pause between attempts makes the loop exit 130 without starting another attempt: `tests/test_run_loop.py::test_signal_during_pause_stops_loop`.
- [ ] A second `SIGTERM` to the loop, sent while the attempt is stopping an agent that ignores `SIGTERM`, still ends with the loop, attempt and agent all gone: `tests/test_run_loop.py::test_second_signal_still_stops_agent`.
- [ ] Regression tests: a loop started with `SIGHUP` ignored carries on after `SIGHUP`: `tests/test_run_loop.py::test_ignored_hangup_stays_ignored`.

## History

- 2026-12-21T21:26:29Z plan-loop → planning
- 2026-12-21T21:26:33Z plan-loop planning → cold-read
- 2026-12-21T21:26:55Z plan-loop: cold read
- 2026-12-21T21:26:57Z plan-loop cold-read → planning
- 2026-12-21T21:27:32Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:27:36Z plan-loop planning → cold-read
- 2026-12-21T21:28:02Z plan-loop: cold read
- 2026-12-21T21:28:03Z plan-loop cold-read → planning
- 2026-12-21T21:37:39Z plan-loop planning → cold-read
- 2026-12-21T21:38:07Z plan-loop: cold read
- 2026-12-21T21:38:09Z plan-loop cold-read → planning
- 2026-12-21T21:38:46Z plan-loop: changed acceptance criteria
- 2026-12-21T21:38:58Z plan-loop planning → cold-read
- 2026-12-21T21:39:21Z plan-loop: cold read
- 2026-12-21T21:39:22Z plan-loop cold-read → planning
- 2026-12-21T21:42:43Z plan-loop planning → to-approve
- 2026-12-21T21:42:51Z plan-loop: renumbered from TASK-PSN3MV
- 2026-12-21T23:23:03Z human to-approve → todo
