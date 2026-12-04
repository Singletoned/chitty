---
title: Name the agent log in `chitty run` error notes
status: done
depends_on:
  - TASK-467
created: 2026-11-19
---

## Description

`chitty run` creates one persistent agent log per ticket attempt (`TASK-467`), but runner error notes recorded on the ticket branch omit its path. When an agent times out, exits non-zero after committing, or stalls without moving the ticket, reading the ticket note does not tell you where the full log lives.

### Scope

In `src/chitty/run.py`:

- Add a required `log_path: Path` parameter (no default) to `_runner_error_note` and `_record_ticket_error`.
- `_runner_error_note` puts a `` Log: `{log_path}`  `` paragraph (separated by a blank line) directly after `` Worktree: `{worktree}`  `` and before any `Error output:` block and `ERROR_RETRY`.
- Pass `run_log_path` from every `_record_ticket_error` call in `_run_ticket_with_log` (rebase, work setup, review preparation, review setup, and the `except ChittyError` catch-all covering agent timeout, non-zero exit after committing, stalled/unchanged runs, and landing errors).
- Add a required `run_log_path: Path` parameter to `_handle_check_failure` and pass `run_log_path` from its three call sites in `_run_check` through to `_record_ticket_error`.

Tests:

- Update `tests/test_property_runner_error_note.py` for the new `log_path: Path` parameter and vary generated `Path` values with Hypothesis.
- Extend `tests/test_run_log.py` (`TestRunLog`) to assert that runner error notes name the exact absolute log path matching the file announced on stderr (`log: ...`) across timeout, non-zero exit after committing, stalled/unchanged runs, and setup failure. Example tests suit these CLI cases because they exercise real child processes and runner phases with no new pure core.

### Out of scope

- The missing-branch `Runner error (review)` note in `_run_ticket_with_log` (writes directly to `main_repo` before any worktree or agent runs).
- `LandingCheckFailed` notes (already point to `.chitty/check.log` as `Review failed (integration)`).
- `AgentStartFailed` (leaves ticket status unchanged with no note when an agent fails before committing anything).
- Changing the `log:` line printed to stderr.

## Acceptance Criteria

- [x] `tests.test_property_runner_error_note.TestRunnerErrorNoteProperties.test_extra_output_has_blank_line_before_fence` and `tests.test_property_runner_error_note.TestRunnerErrorNoteProperties.test_note` (using Hypothesis over generated phases, error text, and `log_path` `Path` values) verify that `_runner_error_note` includes `` \n\nLog: `{log_path}`  `` immediately after `` Worktree: `{worktree}`  `` and before any `Error output:` block and `ERROR_RETRY`.
- [x] In `tests/test_run_log.py`, `tests.test_run_log.TestRunLog.test_timeout`, `tests.test_run_log.TestRunLog.test_setup_failure`, `tests.test_run_log.TestRunLog.test_nonzero_exit_after_commit_error_note_names_log`, and `tests.test_run_log.TestRunLog.test_stalled_agent_error_note_names_log` run real-Git `chitty run` sessions with fake agents and confirm each ticket moves to `error` with `` Log: `<absolute log path>`  `` in its note matching the single log file announced on stderr (and containing the agent's marker for the three agent failures). Regression tests: `make check` passes.

## Plan

Add generated-path note properties and real runner failure tests first, verify they fail, then thread the required log path through runner error and check failure handling. Format, run checks, and hand off for review.

## Notes

Decided: stderr displays paths relative to the main checkout when possible -> resolve the announced path against the checkout before comparing it to the absolute note path, because changing the stderr line is explicitly out of scope. The ticket incorrectly calls the announced path absolute.

Before the fix, both note properties failed on the missing parameter and all four real runner cases failed because their notes omitted the announced log path.

Reviewed: Runner error notes include the attempt log.
1: pass - Both property tests pass in `make check`; applying the tests to the merge base and running `PYTHONPATH="$tmp/src" python -m pytest -q tests/test_property_runner_error_note.py` fails both with the missing fourth argument.
2: pass - `make check` passes (1458 tests); the four named CLI tests applied to the merge base fail because their error notes lack the announced log path. The tests verify the matching file and agent markers.

## Summary

Runner error notes now include the absolute agent log path across setup, check, and agent failures. Added generated note tests and real runner failure coverage; make check passes. Stderr retains its existing relative-path display.

## History

- 2026-11-19T21:18:58Z sunny-white-dormouse → backlog
- 2026-11-19T21:23:48Z sunny-white-dormouse: changed dependencies, description
- 2026-11-29T09:07:23Z zesty-teal-gannet backlog → planning
- 2026-11-29T09:09:20Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T09:09:20Z zesty-teal-gannet planning → cold-read
- 2026-11-29T09:12:12Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T09:12:12Z zesty-teal-gannet cold-read → planning
- 2026-11-29T09:12:32Z zesty-teal-gannet planning → todo
- 2026-11-29T10:28:33Z intrepid-white-heron todo → doing
- 2026-11-29T10:31:01Z intrepid-white-heron: wrote the plan
- 2026-11-29T10:31:46Z intrepid-white-heron: changed notes
- 2026-11-29T10:32:03Z intrepid-white-heron: changed notes
- 2026-11-29T10:34:57Z intrepid-white-heron: changed summary
- 2026-11-29T10:36:54Z intrepid-white-heron doing → review
- 2026-11-29T10:42:59Z eager-pearl-toad: changed notes; ticked acceptance criteria
- 2026-11-29T10:42:59Z eager-pearl-toad review → done
