---
title: Test that reporter failures preserve the original runner error
status: done
priority: low
difficulty: low
created: 2026-11-29
moved_from: TASK-V3S7PA
---

## Description

The `make test` branch coverage report leaves both failure paths in `report_error` (`src/chitty/run.py`) unexercised: starting the reporter raises an error, or the reporter exits nonzero. Preserving the original error in these cases is the contract from `TASK-289`. The live CLI tests currently cover a working reporter and cases where it is not called.

Extend `tests/test_run_error_reporter.py` using the existing conflicting-options error (`chitty run --ticket TASK-1 --mode work`) to trigger reporting without starting an agent. Use a missing executable and a real local reporter that exits 7. Assert the diagnostic for each failure, the original error, and the exit status. Do not change reporting behavior. No property test: the subprocess has two distinct failure modes and each is a fixed example.

## Acceptance Criteria

- [x] In `tests/test_run_error_reporter.py::TestRunErrorReporter::test_reporter_failure_preserves_argument_error`, both a reporter that cannot start and one that exits 7 cause a warning; in both cases `chitty run` prints the original conflicting-options error and exits 1. With `report_error` replaced by a no-op, both cases fail for the missing warning.

## Plan

Add one CLI test with subtests for a missing reporter executable and a reporter exiting 7, asserting each warning, the original argument error, and exit status 1. Verify both subtests fail when report_error is temporarily replaced by a no-op, restore it, then format and run checks.

## Notes

Reviewed: The reporter-failure test exercises both failure modes without changing reporting behavior.
1: pass - `.venv/bin/python -m pytest tests/test_run_error_reporter.py::TestRunErrorReporter::test_reporter_failure_preserves_argument_error -q` passed both subtests; in a temporary worktree with `report_error` replaced by a no-op, the same command failed both subtests on the missing warnings. `make check` passed (1469 tests).

## Summary

Added CLI subtests for reporters that cannot start or exit 7, checking warnings, the original error and exit status. Both subtests failed on their missing warnings when report_error was temporarily disabled; make check passed after restoration.

## History

- 2026-11-29T09:37:44Z honest-bronze-crane → planning
- 2026-11-29T09:37:52Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:38:32Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:38:37Z honest-bronze-crane: renumbered from TASK-V3S7PA
- 2026-11-29T14:53:14Z jolly-indigo-gannet todo → doing
- 2026-11-29T14:55:27Z jolly-indigo-gannet: wrote the plan
- 2026-11-29T14:57:51Z jolly-indigo-gannet: changed summary
- 2026-11-29T14:59:48Z jolly-indigo-gannet doing → review
- 2026-11-29T15:05:16Z intrepid-navy-badger: changed notes; ticked acceptance criteria
- 2026-11-29T15:05:16Z intrepid-navy-badger review → done
