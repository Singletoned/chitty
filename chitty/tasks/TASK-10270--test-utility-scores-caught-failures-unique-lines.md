---
title: 'Test utility scores: caught failures, unique lines'
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10169
created: 2026-12-03
moved_from: TASK-HCJQPK
---

## Description

`TASK-10167` plots how useful each test is against its median run time. Decided with the person, 2026-12-01: measure usefulness two ways. This ticket adds the two scores as pure functions in a new `scripts/test_utility.py`; `TASK-10167` adds the page, `main` and the reading of reports.

In `scripts/test_timings.py`, add a required last field `tree: str | None` to `Run`: the hash ending a `<time>-<tier>-<commit>-<tree>.xml` name, or `None` for older names (`scripts/README.md`, "Test reports"). Make the tree group in `REPORT_NAME` capturing, and rewrite `Run(*match.groups(), results)` in `read_run` to pass `results` then the tree. Add `tree=` to `runs_strategy` in `tests/test_test_timings.py`.

`scripts/test_utility.py` imports nothing from `test_timings` in this ticket. `tests/test_test_utility.py` loads both scripts by path, as `tests/test_test_timings.py` does, and builds `Run` and `Result` values from the loaded `test_timings`. Test IDs are `<classname>.<name>`, as `read_run` builds them.

- `caught_failures(runs) -> dict[str, Fraction]` (exact, so order cannot change sums): failures a test caught on changed code. Ignore runs whose tree is `None`: older reports name `HEAD` even when the tree had changes. Group the rest by tree hash alone, across every tier. Outcome `"failed"` (which includes JUnit errors) is a failure; `"skipped"` is neither a pass nor a failure. Within one tree, across all its runs: a test that failed and never passed catches there; a test that both failed and passed is flaky and gets nothing there. Each tree with `n` catching tests gives each of them `Fraction(1, n)`, so if a broken import fails 200 tests, each gets 1/200. A test's score is the sum of its shares; only tests with a share appear.
- `unique_lines(contexts_by_line: dict[tuple[str, int], set[str]]) -> dict[str, int]`: counts per test the lines it alone ran. Contexts are JUnit test IDs (`TASK-10271` labels real coverage this way; this function does not need it to land). Ignore the empty context `""` (code run outside a test). Only tests with lines appear.

Out of scope: reading `.coverage` or report files, the page, and `main` (`TASK-10167`).

## Acceptance Criteria

- [ ] `tests/test_test_utility.py::test_caught_failures_properties` (Hypothesis property; vary runs over a few trees including `None`, tiers, test IDs and outcomes): the result equals a reference model in the test built from the rule above, and every value is a `Fraction`; adding runs with no tree does not change it; and shuffling the runs gives the same result.
- [ ] `tests/test_test_utility.py::test_unique_lines_properties` (Hypothesis property; vary a mapping of a few files and lines to sets of test IDs, sometimes including `""`): the result equals a reference model in the test that counts, per test, the lines whose non-empty contexts are exactly that one test.
- [ ] Regression tests: `tests/test_test_timings.py` passes.

## Plan

Capture report tree hashes in Run, then implement independent exact failure shares and unique-line counts with property-based reference models and filename regression coverage. Run formatting, checks and tests before handoff.

## Notes

### 2026-12-06T20:26:45Z rosy-fawn-eel

Reviewed: utility scores and report tree parsing meet the requirements; make check passes.
1: pass - pytest tests/test_test_utility.py::test_caught_failures_properties passes; on the merge-base script the new test cannot collect because test_utility.py does not exist. In a temporary copy, replacing caught_failures with return {} makes the property fail for a failed test on tree a.
2: pass - pytest tests/test_test_utility.py::test_unique_lines_properties passes; the merge-base lacks test_utility.py. In a temporary copy, replacing unique_lines with return {} makes the property fail for a line with one test context.
3: pass - pytest -q tests/test_test_timings.py reports 5 passed and 6 subtests passed (combined utility and timings run: 7 passed, 6 subtests passed).

## Summary

Added tree hashes to timing reports and pure utility scoring functions, with property-based reference tests and filename regression coverage. make check and make test pass (1779 tests).

## History

- 2026-12-03T11:03:15Z plan-loop → planning
- 2026-12-03T11:03:38Z plan-loop planning → cold-read
- 2026-12-03T11:04:30Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:04:30Z plan-loop cold-read → planning
- 2026-12-03T11:05:10Z plan-loop planning → to-approve
- 2026-12-03T11:05:15Z plan-loop: renumbered from TASK-HCJQPK
- 2026-12-06T17:42:37Z witty-silver-jay: changed owner, notes
- 2026-12-06T17:42:37Z witty-silver-jay to-approve → to-plan
- 2026-12-06T17:46:43Z plan-loop: changed owner
- 2026-12-06T17:46:43Z plan-loop to-plan → planning
- 2026-12-06T17:47:21Z plan-loop: replaced notes; changed description
- 2026-12-06T17:47:21Z plan-loop planning → cold-read
- 2026-12-06T17:48:40Z plan-loop: changed description, acceptance criteria
- 2026-12-06T17:48:40Z plan-loop cold-read → planning
- 2026-12-06T17:48:47Z plan-loop planning → cold-read
- 2026-12-06T17:49:24Z plan-loop: changed acceptance criteria
- 2026-12-06T17:49:24Z plan-loop cold-read → planning
- 2026-12-06T17:49:26Z plan-loop planning → to-approve
- 2026-12-06T18:26:48Z human: changed owner
- 2026-12-06T18:26:48Z human to-approve → todo
- 2026-12-06T20:13:30Z open-pearl-lapwing todo → doing
- 2026-12-06T20:15:50Z open-pearl-lapwing: wrote the plan
- 2026-12-06T20:18:36Z open-pearl-lapwing: changed summary
- 2026-12-06T20:22:46Z open-pearl-lapwing: changed owner
- 2026-12-06T20:22:46Z open-pearl-lapwing doing → review
- 2026-12-06T20:26:45Z rosy-fawn-eel: changed notes
- 2026-12-06T20:26:45Z rosy-fawn-eel review → done
