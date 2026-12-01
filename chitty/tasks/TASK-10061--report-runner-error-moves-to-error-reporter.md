---
title: Report runner `error` moves to `error_reporter`
status: done
labels:
  - epic:TASK-10153
priority: next
created: 2026-11-27
---

## Description

When `chitty run` moves a ticket to `error`, nothing reaches the configured `error_reporter`. The failure is only in the ticket note and the logs, so an unattended runner fails without anyone noticing. Report these moves too.

Today `report_error` in `src/chitty/run.py` runs only when a `ChittyError` escapes `run()`. Recoverable failures go through `_record_ticket_error` (rebase, setup, check, review preparation, agent and landing phases), which moves the ticket to `error` and returns. The review case with no branch (the `Runner error (review)` edit in `_run_ticket_with_log`) does the same. Neither reports. The tests `test_recoverable_ticket_failure_does_not_call_reporter` and `test_failing_ticket_run_becomes_error_without_reporter` in `tests/test_run_error_reporter.py` pin that old choice. This ticket reverses it: every runner failure should reach one queue (parent `TASK-10153`).

Change:

- `report_error(repo, message: str, context)` takes the message text instead of a `ChittyError`; its three callers in `run()` pass `str(error)`.
- After the edit to `error` succeeds, `_record_ticket_error` sets `context["phase"]` to its `phase` argument and calls `report_error` with `<ID> moved to error (<phase>): <first line of the error>`. Add a `context` parameter to it and to `_run_check` and `_handle_check_failure`, which call it; pass it from `_run_ticket_with_log`. The no-branch review case reports the same way with phase `review`.
- `_run_ticket` sets `context["log"] = str(path)` once it creates the run log.
- `report_error` adds `log_tail` to the context: the last `REPORT_LOG_TAIL_LINES` (a new module constant, 40) lines of one file, read with `errors="replace"`. When `context["phase"]` is `setup` or `check`, the file is `<context["worktree"]>/.chitty/check.log` (`RUN_LOG`), where `run_logged` writes their output. Otherwise it is `context["log"]`. If that key is missing or the file does not exist, leave `log_tail` out.
- Update the `error_reporter` paragraph in `README.md` and the failure bullet in `docs/plan/next-action-and-runner.md`: moves to `error` are reported, and the context gains `log` and `log_tail`.

Out of scope: crashes from non-Chitty exceptions (sibling `TASK-10166`), the landing check failure that sends a ticket back to `doing` (a normal review failure), a setup failure during landing (phase `landing`, so its `log_tail` is the run log), the `--loop` parent, and `chitty.toml` (the plan already set `error_reporter` to Sump).

No property test: these are a few fixed failure paths around subprocesses, each tested by example.

## Acceptance Criteria

- [ ] `tests/test_run_error_reporter.py::TestRunErrorReporter::test_recoverable_ticket_failure_calls_reporter` (renamed from `..._does_not_call_reporter`; its agent commits, then exits 7): the reporter receives a message starting `TASK-1 moved to error (agent):`. Its context has `ticket` `TASK-1`, `phase` `agent`, a `log` path to an existing file under `.git/chitty/run/`, and a `log_tail` string. The ticket is `error` and the reporter exit code 7 only warns. `test_failing_ticket_run_becomes_error_without_reporter` becomes `test_failing_ticket_run_becomes_error_and_reports`, asserting the report exists.
- [ ] New `tests/test_run_error_reporter.py::TestRunErrorReporter::test_setup_failure_reports_check_log_tail`: a `doing` ticket whose `setup` prints `SETUP_MARKER` and exits 9 (as in `test_setup_failure_output_goes_to_the_log`) gives the reporter a message starting `TASK-1 moved to error (setup):` and a context whose `log_tail` contains `SETUP_MARKER`.
- [ ] Regression tests: the other tests in `tests/test_run_error_reporter.py` pass unchanged, so errors that escape `run()` are still reported once and empty queues are not reported.

## Plan

Add failing reporter coverage for agent and setup failures, then thread run context through ticket error paths and attach the appropriate log tail. Update runner documentation, run formatting and checks, and hand off for review.

## Notes

### 2026-12-01T16:28:33Z calm-white-dormouse

The three new reporter tests failed against the unfixed runner: no report file was created for agent or setup errors.

### 2026-12-01T16:41:10Z nimble-khaki-puffin

Reviewed: Runner error reports and log context match the requested behavior.
1: pass - make check passed; both agent reporter tests fail on the merge-base with the branch test changes applied (missing warning and missing report, respectively).
2: pass - make check passed; test_setup_failure_reports_check_log_tail fails on the merge-base with FileNotFoundError for the missing report.
3: pass - make check passed, including the unchanged reporter regression tests (1496 tests passed).

## Summary

Runner error moves now invoke the configured reporter with phase and log context, including setup/check output tails. Added agent and setup regression coverage; make check passed.

## History

- 2026-11-27T08:48:56Z mellow-amber-wren → backlog
- 2026-11-27T08:48:57Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:46Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:58Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:06Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T21:38:27Z sunny-bronze-yellowhammer: changed priority
- 2026-11-30T21:47:50Z sunny-bronze-yellowhammer: changed description
- 2026-12-01T14:20:12Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:48:50Z plan-loop: changed owner
- 2026-12-01T14:48:50Z plan-loop to-plan → planning
- 2026-12-01T14:50:13Z plan-loop: replaced notes; changed title, description
- 2026-12-01T14:50:16Z plan-loop: changed acceptance criteria
- 2026-12-01T14:50:18Z plan-loop: changed acceptance criteria
- 2026-12-01T14:50:21Z plan-loop: changed acceptance criteria
- 2026-12-01T14:50:56Z plan-loop: changed description
- 2026-12-01T14:50:58Z plan-loop: changed acceptance criteria
- 2026-12-01T14:51:31Z plan-loop planning → cold-read
- 2026-12-01T14:52:58Z plan-loop cold-read → planning
- 2026-12-01T14:53:00Z plan-loop: changed description
- 2026-12-01T14:53:03Z plan-loop: changed acceptance criteria
- 2026-12-01T14:53:36Z plan-loop planning → cold-read
- 2026-12-01T14:54:51Z plan-loop: changed description
- 2026-12-01T14:54:51Z plan-loop cold-read → to-approve
- 2026-12-01T16:25:10Z human: changed owner
- 2026-12-01T16:25:10Z human to-approve → todo
- 2026-12-01T16:25:46Z calm-white-dormouse todo → doing
- 2026-12-01T16:28:00Z calm-white-dormouse: wrote the plan
- 2026-12-01T16:28:33Z calm-white-dormouse: changed notes
- 2026-12-01T16:32:05Z calm-white-dormouse: changed summary
- 2026-12-01T16:35:24Z calm-white-dormouse doing → review
- 2026-12-01T16:41:10Z nimble-khaki-puffin: changed notes
- 2026-12-01T16:41:10Z nimble-khaki-puffin review → done
