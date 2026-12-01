---
title: Report runner crashes to `error_reporter`
status: done
labels:
  - epic:TASK-10153
priority: next
depends_on:
  - TASK-10061
created: 2026-12-01
moved_from: TASK-ATB5NA
---

## Description

When `chitty run` crashes with an exception that is not a `ChittyError` (a bug in Chitty, an `OSError`, an assertion), the traceback appears only in the terminal. Under `--loop` the loop stops and nobody is told. Report these crashes to the configured `error_reporter` too, so every runner failure reaches one queue (parent `TASK-10153`).

This builds on `TASK-10061`, which makes `report_error(repo, message: str, context)` take a message string and add `log_tail` itself when the context names a log.

`run()` in `src/chitty/run.py` catches `RunInterrupted` and `ChittyError` only. Add an `except Exception as error` after those two. It sets `context["traceback"] = traceback.format_exc()`, calls `report_error` with `f"{type(error).__name__}: {error}"`, then re-raises so the crash and its exit status stay as they are. `KeyboardInterrupt` and `SystemExit` are not `Exception` subclasses, so they stay unreported.

In `README.md`, rewrite the `error_reporter` paragraph so it runs when `chitty run` fails with a Chitty error or crashes, and list `traceback` among the context keys.

Out of scope: the `--loop` parent process (each child reports its own crash) and crashes before the config loads.

No property test: one fixed code path, tested by example.

## Acceptance Criteria

- [x] New `tests/test_run_error_reporter.py::TestRunErrorReporter::test_crash_reports_and_reraises`: with `chitty.run._preflight` patched to raise `RuntimeError("boom")`, `self.run_cli("run", "--mode", "work")` raises `RuntimeError` (use `assertRaises`; `run_cli` passes `catch_exceptions=False`). The reporter receives the message `RuntimeError: boom` and a context whose `traceback` contains `boom`.
- [x] New `tests/test_run_error_reporter.py::TestRunErrorReporter::test_keyboard_interrupt_outside_phases_does_not_report` (regression test): with `chitty.run._preflight` patched to raise `KeyboardInterrupt`, `self.run_cli("run", "--mode", "work", exit_code=130)` passes (the CLI turns it into exit 130) and the reporter record does not exist.
- [x] Regression tests: the other tests in `tests/test_run_error_reporter.py` pass, so Chitty errors are still reported once and empty queues are not reported.

## Plan

Add crash and interrupt examples, confirm the crash example fails before the fix, then report unexpected exceptions with traceback and re-raise. Update the reporter documentation and run formatting and checks.

## Notes

### 2026-12-01T18:26:37Z zesty-umber-raven

Before the fix, the crash reporter test failed because no reporter record existed; the interrupt regression passed.

### 2026-12-01T18:34:11Z upbeat-violet-urchin

Reviewed: Implementation and README match the requested crash reporting behavior; complete diff inspected.
1: pass - make check passed; on the merge-base with the new test applied, python -m pytest -q tests/test_run_error_reporter.py::TestRunErrorReporter::test_crash_reports_and_reraises failed with FileNotFoundError for the absent reporter record.
2: pass - make check passed the interrupt regression test.
3: pass - make check passed all existing reporter tests (1508 tests passed overall).

## Summary

Unexpected runner exceptions are reported with their traceback and re-raised; interrupts and existing Chitty error handling are unchanged. Reporter examples and make check pass.

## History

- 2026-12-01T14:51:09Z plan-loop → todo
- 2026-12-01T14:51:15Z plan-loop: changed acceptance criteria
- 2026-12-01T14:51:21Z plan-loop: changed owner
- 2026-12-01T14:51:21Z plan-loop todo → planning
- 2026-12-01T14:51:33Z plan-loop planning → cold-read
- 2026-12-01T14:53:15Z plan-loop cold-read → planning
- 2026-12-01T14:53:17Z plan-loop: changed description
- 2026-12-01T14:53:19Z plan-loop: changed acceptance criteria
- 2026-12-01T14:53:33Z plan-loop: changed acceptance criteria
- 2026-12-01T14:53:38Z plan-loop planning → cold-read
- 2026-12-01T14:54:53Z plan-loop cold-read → to-approve
- 2026-12-01T14:55:03Z plan-loop: renumbered from TASK-ATB5NA
- 2026-12-01T16:24:21Z human: changed owner
- 2026-12-01T16:24:21Z human to-approve → todo
- 2026-12-01T18:21:22Z zesty-umber-raven todo → doing
- 2026-12-01T18:23:47Z zesty-umber-raven: wrote the plan
- 2026-12-01T18:26:37Z zesty-umber-raven: changed notes, summary
- 2026-12-01T18:28:40Z zesty-umber-raven doing → review
- 2026-12-01T18:34:11Z upbeat-violet-urchin: changed notes; ticked acceptance criteria
- 2026-12-01T18:34:11Z upbeat-violet-urchin review → done
