---
title: Notify when `chitty run --loop` runs out of work
status: todo
labels:
  - epic:empty-queue
created: 2026-12-06
moved_from: TASK-MZDJXG
---

## Description

`chitty run --loop` (`run_loop` in `src/chitty/run.py`) runs each attempt as a child `chitty run` and only prints `no ticket` to stderr when the queue is empty. The person does not notice until they ask an agent why nothing is happening.

Add an optional `chitty.toml` setting `idle_command` (`src/chitty/config.py`, validated like `error_reporter`), run without a shell, with a `{message}` placeholder.

- **When:** an idle streak is a run of consecutive attempts that exit `NO_NEXT_TICKET_EXIT`. The loop runs `idle_command` once, right after the first attempt of each idle streak, including when the loop's first attempt is idle. An attempt that exits `0` ends the streak.
- **Message:** every `NoNextTicket` exit of `chitty run` (the queue in `store.py`, and the two in `planning.py`) writes the full error text, `str(error)`, to `<git common dir>/chitty/idle-summary.txt`, replacing any earlier file. Hook it where `cli.py` catches `NoNextTicket`, calling a helper in `run.py` so `cli.py` stays thin. The loop reads that file for `{message}`; if it is missing, the loop fails loudly, as the file must exist after an idle exit.
- **Running it:** reuse the command handling of `report_error` in `run.py`: split like a shell, substitute per word, warn on failure, keep looping.

Document the setting in `docs/plan/config.md`. The person chooses the command (for example `terminal-notifier -title Chitty -message {message}` on macOS); Chitty sends no notification itself.

Out of scope: a single `chitty run` without `--loop`; this repository's `chitty.toml`.

## Acceptance Criteria

- [ ] A new Hypothesis test `tests/test_run_loop.py::test_idle_command_runs_once_per_idle_streak` varies a sequence of attempt exit codes (`0` and `NO_NEXT_TICKET_EXIT`, ending in a stopping code) and checks `idle_command` runs exactly once per idle streak, with `{message}` replaced by the text in `idle-summary.txt`. The fake for `chitty.run.subprocess.run` tells attempts and `idle_command` apart by argv, and writes a different summary to the file before each idle attempt, so the test fails if the loop ignores the file.
- [ ] A new test `tests/test_run_loop.py::test_failing_idle_command_warns_and_continues` checks that a failing `idle_command` prints a warning and the loop keeps running, as a failing `error_reporter` does.
- [ ] A new test in `tests/test_cli.py` (or the file testing `chitty run` exit codes) checks that `chitty run` with no runnable ticket exits `NO_NEXT_TICKET_EXIT` and writes its full `no next ticket` text to `idle-summary.txt`.

## History

- 2026-12-06T11:31:39Z calm-indigo-vole → planning
- 2026-12-06T11:32:03Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:34:47Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:34:47Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:35:16Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:36:27Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:36:27Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:36:30Z calm-indigo-vole: changed acceptance criteria
- 2026-12-06T11:37:01Z calm-indigo-vole planning → todo
- 2026-12-06T11:37:16Z calm-indigo-vole: renumbered from TASK-MZDJXG
