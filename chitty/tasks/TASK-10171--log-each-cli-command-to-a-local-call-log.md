---
title: Log each CLI command to a local call log
status: done
labels:
  - epic:usage-tracking
depends_on:
  - TASK-10277
created: 2026-12-01
moved_from: TASK-YJXGT6
---

## Description

Log every CLI command with `record_call` from `src/chitty/call_log.py` (`TASK-10277`, which says why and describes the record). Wrap `_Group.invoke` in `src/chitty/cli.py`, so that successes and every kind of failure are logged: `ChittyError`, usage errors, `click` exits, `SystemExit` (`cold-read` uses `sys.exit`), interrupts and unexpected exceptions. Only the top-level group records, so each call logs one line.

- `command` is the registered name; subcommands are joined with a space (`import backlog-md`). An unregistered name is null, because a mistyped command can hold ticket text; a key of `COMMAND_HINTS`, such as `update`, is logged as itself. Names are known when `resolve_command` runs, before the subcommand is parsed, so a parse failure still logs its command.
- `options` are the options given on the command line (`ParameterSource.COMMANDLINE`), not arguments, each as its longest declared name, such as `--description-file`, and never with values. It is empty when parsing the command fails or stops, as with `--help`. The subcommand's context is gone once `super().invoke` returns, so collect the names inside it (for example in a base command class set as `command_class` on `_Group` and on the `import` group, which `CriteriaOrderCommand` and `GuideCommand` also subclass) and pass them up through `ctx.meta`, which nested contexts share.
- `exit_code` is what the process exits with: for example 2 for usage errors, 3 (`NO_NEXT_TICKET_EXIT`) for an idle queue, and 1 for an unexpected exception, an interrupt, or a `SystemExit` with a message (a `SystemExit` of None is 0).
- `error` is null when `exit_code` is 0. Otherwise it is the class name of the original exception, never its message: the `ChittyError` (or subclass), not the `ClickException` wrapping it; `NoNextTicket`, not the `Exit` that follows; `SystemExit` or `Exit` only when nothing else caused the exit.

The command's output, exit status and exceptions do not change. Calls that never reach `invoke` (`chitty` alone, group-level `--help` and `--version`, an unknown group option, shell completion) are not logged.

Out of scope: MCP calls and changing `record_call`.

Tests take the `cli` fixture, so they never touch the real log.

## Acceptance Criteria

- [ ] `tests/test_cli_call_log.py::test_options_logged_without_values`, a Hypothesis property: for any subset of `chitty edit`'s options that can be given together, short or long, with valid values that hold a sentinel where free text is allowed (never `-`, which reads stdin), the last line's `options` is exactly that subset's longest names, sorted, and the sentinel is not in the log, whether the ticket exists or not.
- [ ] `tests/test_cli_call_log.py::test_outcome_logged`, a subtest per row (fixed set), asserts `command`, `exit` and `error` of the one line logged, and that the process exits with that status: `list` success (`list`, 0, null); `show` of a missing ticket (`show`, 1, `ChittyError`); `edit` with a bad status (`edit`, 2, `BadParameter`); an unregistered command (null, 2, `NoSuchCommand`); `update` (`update`, 2, `UsageError`); `import backlog-md` into a context that is not empty (`import backlog-md`, 1, `ChittyError`); idle `next` (`next`, 3, `NoNextTicket`); `list` patched to raise `KeyError` (`list`, 1, `KeyError`); `cold-read` patched to return 7 (`cold-read`, 7, `SystemExit`); `edit --help` (`edit`, 0, null). `--version` logs nothing.

## Plan

Address review by putting every outcome case in a subtest and checking exactly one log record per invocation; run focused tests, formatting and checks.

## Notes

### 2026-12-06T03:39:37Z mellow-lilac-heron

Review failed (tests): The outcome table does not independently verify every required row.
1: pass - `.venv/bin/python -m pytest tests/test_cli_call_log.py -q` passes; applying the test to the merge base and running with its `src` on `PYTHONPATH` fails with `IndexError` because no call is logged.
2: fail - The import, patched KeyError and patched cold-read cases are outside subtests; the two patched cases also never assert exactly one new line, so duplicate or absent logging can go undetected. Put every required row in a subtest and assert the line count for each. The focused tests pass on the branch and fail on the merge base with `assert 0 == (0 + 1)`.

### 2026-12-06T03:59:30Z golden-khaki-stoat

Reviewed: Call logging and the required tests meet the criteria; the earlier subtest finding is resolved.
1: pass - `.venv/bin/python -m pytest tests/test_cli_call_log.py -q` passes; running the test against the merge base with its `src` on `PYTHONPATH` fails with `IndexError` because no record exists.
2: pass - The focused test passes all 14 subtests; against the merge base each outcome subtest fails with `assert 0 == (0 + 1)`. `make check` passes.

## Summary

Addressed review: each required outcome has a subtest and asserts exactly one new record. Focused tests and make check pass; prior review verified tests fail without logging.

## History

- 2026-12-01T15:33:23Z plan-loop → to-plan
- 2026-12-01T15:33:29Z plan-loop: renumbered from TASK-YJXGT6
- 2026-12-03T12:48:36Z plan-loop: changed owner
- 2026-12-03T12:48:36Z plan-loop to-plan → planning
- 2026-12-03T12:50:25Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T12:50:25Z plan-loop planning → cold-read
- 2026-12-03T12:51:02Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-03T12:53:05Z plan-loop: changed description, acceptance criteria
- 2026-12-03T12:53:20Z plan-loop: changed acceptance criteria
- 2026-12-03T12:54:15Z plan-loop cold-read → planning
- 2026-12-03T12:54:17Z plan-loop planning → to-approve
- 2026-12-03T14:30:07Z human: changed owner
- 2026-12-03T14:30:07Z human to-approve → todo
- 2026-12-06T03:07:51Z open-quartz-wren todo → doing
- 2026-12-06T03:11:33Z open-quartz-wren: wrote the plan
- 2026-12-06T03:24:13Z open-quartz-wren: changed summary
- 2026-12-06T03:33:22Z open-quartz-wren: changed owner
- 2026-12-06T03:33:22Z open-quartz-wren doing → review
- 2026-12-06T03:39:37Z mellow-lilac-heron: changed acceptance criteria, notes
- 2026-12-06T03:39:37Z mellow-lilac-heron review → doing
- 2026-12-06T03:44:03Z brisk-ebony-newt: wrote the plan
- 2026-12-06T03:44:34Z brisk-ebony-newt: changed summary
- 2026-12-06T03:52:54Z brisk-ebony-newt: changed owner
- 2026-12-06T03:52:54Z brisk-ebony-newt doing → review
- 2026-12-06T03:59:30Z golden-khaki-stoat: changed notes
- 2026-12-06T03:59:30Z golden-khaki-stoat review → done
