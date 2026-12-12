---
title: '`run --loop`: stop when idle; add `--forever`'
status: todo
labels:
  - needs-minor
  - epic:TASK-10153
priority: high
created: 2026-12-12
moved_from: TASK-AQZKY8
---

## Description

Today `chitty run --loop` never ends: when no ticket is ready it waits 60 seconds and tries again (`run_loop` in `src/chitty/run.py`). The person wants a loop that finishes once the queue is empty, so a Mac left running it can sleep afterwards, and an explicit option for the old behaviour.

Change:

- `--loop` keeps running attempts while they succeed, and stops with exit 0 at the first attempt that finds no ticket (exit `NO_NEXT_TICKET_EXIT`). If `idle_command` is configured it runs once before the loop exits, as it does today on entering an idle streak.
- New `--forever` flag keeps today's behaviour: on an idle queue, wait 60 seconds and try again. `--forever` works on its own (it implies `--loop`), and `--loop --forever` means the same. It cannot be used with `--ticket`, like `--loop`.
- Failures and interruptions stop both, as today.
- Update the `--loop` help text and the `chitty run` part of `README.md` (the example near line 59 and the paragraph near line 221).

Labelled `needs-minor`: anyone relying on `--loop` waiting forever must switch to `--forever`.

Out of scope: keeping the Mac awake (TASK-10484); the 60-second pause after a successful attempt.

## Acceptance Criteria

- [ ] Property test `tests/test_property_run_outcome.py::test_loop_step` covers both loop kinds: for any return code, `0` continues; `NO_NEXT_TICKET_EXIT` continues under `--forever` and otherwise stops with exit 0; any other code stops with its shell exit code, as today.
- [ ] New test `tests/test_run_loop.py::test_loop_stops_when_idle`: with attempts exiting `0`, `0`, `NO_NEXT_TICKET_EXIT` and `idle_command` configured, `run_loop` without forever runs exactly three attempts, runs `idle_command` once, reports no error to `error_reporter`, does not sleep after the last attempt, and returns 0; with forever it runs a fourth attempt. Regression tests: the rest of `tests/test_run_loop.py` passes, using forever where a test needs the loop to go on past an idle queue.
- [ ] CLI test in `tests/test_run_loop.py`, with `run_loop` replaced by a recorder: `run --forever` and `run --loop --forever` both start the loop with forever on, `run --loop` starts it with forever off, and `run --forever --ticket 1` is a usage error that starts no loop.

## History

- 2026-12-12T11:50:54Z plucky-zinc-wren → planning
- 2026-12-12T11:50:59Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:51:23Z plucky-zinc-wren: cold read
- 2026-12-12T11:51:24Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:51:38Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:51:39Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:52:00Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:52:16Z plucky-zinc-wren: cold read
- 2026-12-12T11:52:18Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:52:24Z plucky-zinc-wren planning → todo
- 2026-12-12T11:52:27Z plucky-zinc-wren: renumbered from TASK-AQZKY8
