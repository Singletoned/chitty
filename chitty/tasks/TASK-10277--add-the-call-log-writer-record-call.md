---
title: Add the call log writer, `record_call`
status: todo
labels:
  - epic:usage-tracking
depends_on:
  - TASK-310
created: 2026-12-03
moved_from: TASK-PXZK92
---

## Description

The person decided (2026-12-01) to track how Chitty is used over time, on this machine only: which commands and options are used, how often they fail, and which could be removed. Today only `chitty run` agent sessions are logged, in `usage_path(project)` (`src/chitty/config.py`). This ticket adds the log's writer; `TASK-10171` calls it from the CLI and another ticket from MCP, so the two cannot diverge.

Add `src/chitty/call_log.py` with:

- `calls_path(started: datetime) -> Path`: `chitty_data_path() / "calls" / "<YYYY-MM>.jsonl"`, by the UTC month of `started`. It converts an aware time to UTC and raises `ValueError` for a naive one. It is separate from the session log, which holds one project's agent sessions. Monthly files are easy to delete.
- `record_call(*, front_end: Literal["cli", "mcp"], command: str | None, options: Iterable[str], exit_code: int | None, error: str | None, started: datetime, seconds: float) -> None`: append one compact JSON line, in a single write, with:
  - `started`: converted to UTC, ISO format with microseconds, ending in `Z`
  - `seconds`: rounded to 3 places
  - `front_end`, `command`, `error`: as given
  - `options`: sorted, without duplicates
  - `exit`: `exit_code`
  - `project`: `load_repo_config(find_root(Path.cwd())).project`, or null when either raises `ChittyError` (no repository, invalid config)
  - `actor`: `actor()`, or null when it raises `ChittyError`

Any other failure (including a naive `started`) prints one `warning: cannot write call log: <error>` line on stderr and raises nothing, as `_record_usage` in `src/chitty/run.py` does. Logging is always on; there is no setting.

Document the log in `README.md`, beside the usage log, and add the module to `docs/plan/module-layout.md`.

Every test takes the `repo` fixture, which clears the actor variables and sets a temporary `XDG_DATA_HOME`. `TASK-310` comes first because, once the CLI logs, tests that skip that fixture would write to the real log.

Out of scope: calling it, a report over the log, pruning old files, sending data off the machine, and the session log.

## Acceptance Criteria

- [ ] `tests/test_call_log.py::test_records_round_trip`, a Hypothesis property: for any sequence of calls in one month with any text (newlines, non-ASCII) in `command`, `options` and `error`, the log holds one JSON line per call, in order, with the fields given, `options` sorted and unique.
- [ ] `tests/test_call_log.py::test_calls_path_uses_utc_month`, a Hypothesis property: for any aware time in any zone, the file is named for that instant's UTC month; a naive time raises `ValueError`.
- [ ] `tests/test_call_log.py::test_project_and_actor` (small fixed set): both are filled in a repository; `project` is null outside one, with invalid config, or with none set; `actor` is null when none can be determined.
- [ ] `tests/test_call_log.py::test_write_failure_warns` (one fixed failure): when `calls` is a file, not a directory, `record_call` returns and prints one warning on stderr.

## History

- 2026-12-03T12:50:58Z plan-loop → planning
- 2026-12-03T12:51:10Z plan-loop planning → cold-read
- 2026-12-03T12:53:02Z plan-loop: changed description, acceptance criteria
- 2026-12-03T12:53:18Z plan-loop: changed description
- 2026-12-03T12:54:08Z plan-loop: changed description
- 2026-12-03T12:54:10Z plan-loop cold-read → planning
- 2026-12-03T12:54:12Z plan-loop planning → to-approve
- 2026-12-03T12:54:25Z plan-loop: renumbered from TASK-PXZK92
- 2026-12-03T15:19:12Z human: changed owner
- 2026-12-03T15:19:12Z human to-approve → todo
