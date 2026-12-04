---
title: Keep the failing check output when `chitty run` says main fails the check
status: done
created: 2026-11-28
---

## Description

### Why

When `chitty run` starts a fresh `todo` ticket and `_run_check` (`src/chitty/run.py`) fails with `MainCheckFailed`, no agent runs. The persistent run log under `.git/chitty/run/<ID>-<timestamp>Z.log` stays 0 bytes, the error names only relative `.chitty/check.log` without its worktree, and the next run overwrites `.chitty/check.log` in the ticket worktree. Anyone diagnosing why `main` failed the check loses the output.

### Change

In `src/chitty/run.py`:

- Add module-level constant `MAIN_CHECK_TAIL_LINES = 30`.
- Add pure helper `main_check_failure_message(returncode: int, check_log: str, run_log: Path, output: str) -> str`:
  - First line: `` f"main fails the check (check exited with status {returncode}; output in `{check_log}`, saved in `{run_log}`); fix `main`, then restart `chitty run`" ``.
  - If `output.splitlines()` is non-empty, append `"\n\n"` and the last `MAIN_CHECK_TAIL_LINES` lines joined by `"\n"`.
  - If `output.splitlines()` is empty, return the first line only.
- Pass the persistent run log (`log: BinaryIO`, opened by `_run_ticket`, and its absolute `Path` `run_log_path`) into `_run_ticket_with_log` and `_run_check`.
- In `_run_check`'s `MainCheckFailed` branch (`action.mode == "work"`, `selected_status == "todo"`, no branch work, clean before check):
  1. Read raw bytes from `branch_repo.root / RUN_LOG` (where `RUN_LOG` is `chitty.commands.RUN_LOG`), write them to `log`, and call `log.flush()`.
  2. Qualify the check log path with `display_path(branch_repo.root / RUN_LOG, main_root)` (for example `.worktrees/task-1/.chitty/check.log`).
  3. Record the ticket note as `` f"Not started: `main` fails the check: check exited with status {returncode}; output in `{qualified_check_log}` (saved in `{run_log_path}`)" `` — keeping raw check output out of the ticket note so Markdown-like check output cannot break task files.
  4. Raise `MainCheckFailed(main_check_failure_message(returncode, qualified_check_log, run_log_path, raw_bytes.decode("utf-8", errors="replace")))`.

### Out of scope

Changing `_handle_check_failure` for `doing`/`error` check failures or `setup` failures; changing `landing check` messages; capturing runner failures in Sump (`TASK-10061`).

## Acceptance Criteria

- [x] In `tests/test_run_log.py::TestMainCheckFailureMessage::test_tail_and_paths`, a Hypothesis property test of `main_check_failure_message` draws `returncode` (1 to 255), a relative `check_log` path string, an absolute `run_log` `Path`, and `output` built by joining 0 to 60 lines (without embedded line breaks) with `"\n"`. Assert independently of `MAIN_CHECK_TAIL_LINES` that: the first line contains `main fails the check`, `status {returncode}`, `` `{check_log}` ``, and `` `{run_log}` ``; when `output.splitlines()` is empty, the message is that single line only; otherwise the lines after a blank separator line equal `output.splitlines()[-30:]`. Fails without the change.
- [x] In `tests/test_next.py::TestNext`, update `test_run_check_failure_on_todo_ticket_stops_run` (printing 40 numbered lines so the complete check log has 42 lines including header and `# exit 1` trailer) and `test_run_check_failure_on_todo_ticket_with_only_ticket_commits_stops_run`: the persistent log under `.git/chitty/run/TASK-1-*.log` matches `(worktree / ".chitty/check.log").read_bytes()` and keeps the failing output after `.chitty/check.log` is overwritten; `result.stderr` includes `.worktrees/task-1/.chitty/check.log`, the absolute run log path, and the last 30 lines of the complete check log (omitting earlier lines such as `check line 11` when 42 lines are logged); and the ticket note names both `.worktrees/task-1/.chitty/check.log` and the absolute run log path without copying raw check lines into the note. Fails without the change. Regression tests: `tests/test_next.py::TestNext::test_run_check_failure_records_markdown_like_output`, `tests/test_next.py::TestNext::test_run_check_failure_on_doing_ticket_starts_agent`, and `tests/test_run_log.py::TestRunLog::test_setup_failure` pass unchanged. `make check` passes.

## Plan

Add property and runner regression tests first, verify they fail, then preserve check bytes in the run log and report qualified paths and a 30-line tail. Update runner design notes, format, and run checks.

## Notes

Before the fix, the new property test failed because the message helper was missing and both runner tests failed because the persistent log was empty.

Reviewed: Preserves the fresh-ticket check output and reports its paths and tail.
1: pass - The property test passes in make check; applying the test to the merge base and running PYTHONPATH=src .venv/bin/python -m pytest reported ImportError for the missing helper.
2: pass - make check passed (1438 tests), including the specified regression tests. Both updated runner tests failed on the merge base with empty persistent logs, using PYTHONPATH=src and pytest, and pass with the change.

## Summary

Preserved fresh-ticket main check output in the persistent run log, with qualified paths and a 30-line stderr tail. Added property and runner tests; verified the new tests failed before the fix and make check passes.

## History

- 2026-11-28T19:56:23Z witty-white-ibis → backlog
- 2026-11-28T19:56:24Z witty-white-ibis: changed notes
- 2026-11-28T20:27:07Z witty-white-ibis backlog → planning
- 2026-11-28T20:28:17Z witty-white-ibis: replaced notes; changed description, acceptance criteria
- 2026-11-28T20:28:17Z witty-white-ibis planning → cold-read
- 2026-11-28T20:29:55Z witty-white-ibis: changed acceptance criteria
- 2026-11-28T20:29:55Z witty-white-ibis cold-read → planning
- 2026-11-28T20:29:57Z witty-white-ibis planning → todo
- 2026-11-28T23:46:32Z upbeat-jade-marten todo → doing
- 2026-11-28T23:48:43Z upbeat-jade-marten: wrote the plan
- 2026-11-28T23:49:17Z upbeat-jade-marten: changed notes
- 2026-11-28T23:51:55Z upbeat-jade-marten: changed summary
- 2026-11-28T23:53:44Z upbeat-jade-marten doing → review
- 2026-11-28T23:59:02Z jolly-jade-newt: changed notes; ticked acceptance criteria
- 2026-11-28T23:59:02Z jolly-jade-newt review → done
