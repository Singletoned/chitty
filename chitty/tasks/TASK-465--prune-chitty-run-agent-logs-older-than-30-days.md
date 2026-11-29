---
title: Prune `chitty run` agent logs older than 30 days
status: done
depends_on:
  - TASK-467
created: 2026-11-19
---

## Description

`chitty run` writes one persistent agent log per ticket attempt to `<git common dir>/chitty/run/<ID>-<stamp>.log` (`TASK-467`), and nothing deletes old logs. Prune logs older than 30 days at the start of every `chitty run`.

### Scope

In `src/chitty/run.py`:

- Add module-level constant `RUN_LOG_RETENTION = timedelta(days=30)` and pure helper `should_prune_log(name: str, modified: datetime, now: datetime, locked_ids: AbstractSet[str]) -> bool` (both `modified` and `now` are timezone-aware `datetime` values):
  - Returns `True` iff `name` ends with `.log`, the part after the final `-` (before `.log`) matches `[0-9]{20}Z` via `re.fullmatch` (matching `log_path`), the part before the final `-` parses via `TaskId.parse` and equals its canonical `str(task_id)`, that ticket ID is not in `locked_ids`, and `now - modified > RUN_LOG_RETENTION` (exactly 30 days is kept).
- Add `_prune_run_logs(root: Path)` and call it in `run()` right after `_remove_merged_branches(main_repo)` and before `_land_pending` / `_lock_ticket`, so it runs on every `chitty run` with or without `--ticket`.
- `_prune_run_logs` inspects only direct regular files (skipping directories and symlinks) in `<git common dir>/chitty/run`, returns quietly if `git_common_dir` is `None` or the directory does not exist, fetches `locks.locked_ids(root)` and `datetime.now(UTC)`, and unlinks files where `should_prune_log` is `True`. Ignore `FileNotFoundError` from concurrent removal (around `stat` and `unlink`); on any other `OSError` from `unlink`, print a `warning:` line naming the path and error to `sys.stderr` and continue the run.

Tests in `tests/test_run_log.py`:

- Add Hypothesis properties for `should_prune_log` on `TestLogPath`.
- Add real-Git CLI tests on `TestRunLog` covering pruning on `chitty run` (with and without `--ticket`), keeping recent/locked/non-matching/`.lock` files (holding `locks.run_lock` on a separate ticket ID such as `TASK-2` so the run is not blocked), and warning + continuing on an `OSError` from `unlink` (using the `tests/test_inbox.py` pattern of fault-injecting `Path.unlink` on one real file).

### Out of scope

- Pruning `*.lock` files, usage logs, or files in subdirectories.
- Adding a retention config setting or standalone prune CLI command.

## Acceptance Criteria

- [x] `tests.test_run_log.TestLogPath.test_should_prune_log_properties` uses Hypothesis over generated `TaskId`s, `log_path` filenames, aware timestamps (including the exact 30-day boundary), `locked_ids`, and invalid filenames (including `*.lock`, non-canonical IDs, Unicode digits, and malformed stamps) to verify `should_prune_log` returns `True` iff the name matches `<canonical TaskId>-[0-9]{20}Z.log`, its ticket ID is unlocked, and `now - modified > RUN_LOG_RETENTION`.
- [x] `tests.test_run_log.TestRunLog.test_prune_old_logs_on_run` and `tests.test_run_log.TestRunLog.test_prune_warns_and_continues_on_unlink_error` verify via `chitty run` (with and without `--ticket`) that unlocked matching logs older than 30 days are deleted while logs at or under 30 days, logs for locked tickets, non-matching `.log` files, and `*.lock` files remain, and an `OSError` on `unlink` prints a `warning:` to stderr without stopping the run. Regression tests: `make check` passes.

## Plan

Fix review gaps by preserving the timestamp when generating non-canonical IDs and freezing the runner clock for a real-file exact retention boundary; verify each test detects its corresponding mutation, then format and run checks.

## Notes

Review failed (tests): The required boundary and non-canonical filename cases are not actually exercised.
1: fail - `lower` lowercases the whole filename, including the required uppercase stamp `Z`, so it never tests a non-canonical ID with an otherwise valid filename. Generate a non-canonical ID while preserving the stamp. In a temporary merge-base worktree, deleting the canonical-ID check still yielded `1 passed` for `pytest -q tests/test_run_log.py::TestLogPath::test_should_prune_log_properties`. The unmodified merge-base produced ImportError for the missing helper.
2: fail - The CLI pruning test uses 29 and 31 days, but does not verify a file exactly 30 days old remains, as required. Control the runner clock and file mtime to exercise the exact boundary. On the merge base, the two new CLI tests failed respectively with `True is not false` and missing `warning:`; `make check` on the branch passed (1464 tests).

Review fixes: removing the canonical ID check makes the explicit property example fail; changing the retention comparison to include exactly 30 days makes the CLI boundary test fail. Both pass with the implementation restored.

Reviewed: Previous review findings on canonical IDs and the exact boundary are resolved.
1: pass - Hypothesis property passes in make check; on merge base with branch tests and PYTHONPATH pointing at base src, pytest fails with ImportError for should_prune_log. The explicit lowercase ID example preserves the stamp.
2: pass - make check: 1464 passed, 820 subtests passed. On merge base with branch tests and PYTHONPATH pointing at base src, pytest fails both CLI tests: old log still exists and warning is absent. The frozen clock exercises exactly 30 days.

## Summary

Prunes old unlocked canonical agent logs, warns on unlink errors, and tests canonical IDs and the exact 30-day boundary. Mutation checks and make check passed.

## History

- 2026-11-19T21:18:54Z sunny-white-dormouse → backlog
- 2026-11-19T21:23:46Z sunny-white-dormouse: changed dependencies
- 2026-11-19T21:23:50Z sunny-white-dormouse: changed description
- 2026-11-29T10:31:03Z zesty-teal-gannet backlog → planning
- 2026-11-29T10:31:59Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T10:31:59Z zesty-teal-gannet planning → cold-read
- 2026-11-29T10:34:41Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T10:34:41Z zesty-teal-gannet cold-read → planning
- 2026-11-29T10:35:08Z zesty-teal-gannet planning → cold-read
- 2026-11-29T10:37:26Z zesty-teal-gannet: changed description
- 2026-11-29T10:37:26Z zesty-teal-gannet cold-read → planning
- 2026-11-29T10:37:51Z zesty-teal-gannet planning → todo
- 2026-11-29T11:07:56Z calm-lilac-falcon todo → doing
- 2026-11-29T11:10:25Z calm-lilac-falcon: wrote the plan
- 2026-11-29T11:13:57Z calm-lilac-falcon: changed summary
- 2026-11-29T11:16:05Z calm-lilac-falcon doing → review
- 2026-11-29T11:22:17Z able-ebony-crane: changed acceptance criteria, notes
- 2026-11-29T11:22:17Z able-ebony-crane review → doing
- 2026-11-29T11:25:33Z tidy-ochre-ibis: wrote the plan
- 2026-11-29T11:28:19Z tidy-ochre-ibis: changed notes, summary
- 2026-11-29T11:30:28Z tidy-ochre-ibis doing → review
- 2026-11-29T11:36:22Z lively-jade-gannet: changed notes; ticked acceptance criteria
- 2026-11-29T11:36:22Z lively-jade-gannet review → done
