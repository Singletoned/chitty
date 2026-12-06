---
title: 'Test utility scores: caught failures, unique lines'
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
depends_on:
  - TASK-10169
created: 2026-12-03
moved_from: TASK-HCJQPK
---

## Description

`TASK-10167` plots how useful each test is against its median run time. Decided with the person, 2026-12-01: measure usefulness two ways. This ticket adds the two scores as pure functions in a new `scripts/test_utility.py`; `TASK-10167` adds the page and `main`.

Reuse `read_run` from `scripts/test_timings.py` (`import test_timings`; the new test loads the script by path as `tests/test_test_timings.py` does). Add a required last field `tree: str | None` to `Run`: the hash ending a `<time>-<tier>-<commit>-<tree>.xml` name, or `None` for older names (`scripts/README.md`, "Test reports"). Make the tree group in `REPORT_NAME` capturing and pass it to `Run` in `read_run`; update `runs_strategy` in `tests/test_test_timings.py`. Test IDs are `<classname>.<name>`, as `read_run` builds them.

- `caught_failures(runs) -> dict[str, Fraction]` (exact, so order cannot change sums): failures a test caught on changed code. Use runs with a tree, from every tier; older reports name `HEAD` even when the tree had changes. A test catches at a tree when it failed there and never passed there (skips do not count as passes). A test that failed and passed at one tree is flaky: it gets nothing and does not share that tree. Each catching tree gives one point, shared equally among its catching tests; a tree with none gives no point, so if a broken import fails 200 tests, each gets 1/200. Only tests with points appear.
- `unique_lines(contexts_by_line) -> dict[str, int]`: takes a mapping from `(file, line)` to the coverage contexts that ran it (JUnit IDs, labelled by `TASK-10271`; used as they are), and counts per test the lines it alone ran. Ignore the empty context (code run outside a test). Only tests with lines appear.

Out of scope: reading `.coverage`, the page, and `main` (`TASK-10167`).

## Acceptance Criteria

- [ ] `tests/test_test_utility.py::test_caught_failures_properties` (Hypothesis property; vary runs over a few trees including `None`, tiers, test IDs and outcomes): runs with no tree do not change the result; a test with both a pass and a failure at a tree gets nothing from it; the scores sum to the number of trees where at least one test failed and never passed; and shuffling the runs gives the same result.
- [ ] `tests/test_test_utility.py::test_unique_lines_properties` (Hypothesis property; vary a mapping of a few files and lines to sets of test IDs, sometimes including `""`): the counts sum to the number of lines whose non-empty contexts are exactly one test, and every counted test is one of those contexts.
- [ ] Regression tests: `tests/test_test_timings.py` passes.

## Notes

### 2026-12-06T17:42:37Z witty-silver-jay

Sent back to planning: its planning record was lost, so it never reached the approval page (decided with the person 2026-12-06).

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
