---
title: Test timings summary script for the retro
status: done
labels:
  - epic:TASK-10152
priority: next
depends_on:
  - TASK-591
created: 2026-11-22
---

## Description

`make check` and `make test` save one JUnit XML report per run in `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/`, named `<UTC time>-<tier>-<commit>.xml` (for example `20261201T143132Z-check-c479c6068.xml`; `Makefile` lines 26 and 29, `TASK-591`). Nothing reads them yet. Add `scripts/test_timings.py`, run as `python3 scripts/test_timings.py` from anywhere in the repository (any worktree finds the same directory), so the retro can see which tests are slow (input to `TASK-593`, the slow marker) and which tests both passed and failed at one commit.

Follow `scripts/retro.py`: standard library only, no LLM, changes nothing, plain text output.

Reading (the boundary):

- Directory: `git rev-parse --path-format=absolute --git-common-dir` plus `chitty/test-runs`. If it does not exist, exit non-zero with an error naming the path.
- Read every `*.xml` there. A name not matching `^(\d{8}T\d{6}Z)-([a-z]+)-([0-9a-f]+)(?:-[0-9a-f]+)?\.xml$` (the optional last part is the working-tree hash from `TASK-10169`, ignored here), or a file that is not valid XML, stops the script with an error naming the file.
- Each `<testcase>` is one `Result(seconds: float, outcome: str)`, keyed by test ID `<classname>.<name>`: `seconds` from `time`, `outcome` `failed` if it has a `<failure>` or `<error>` child, `skipped` if it has `<skipped>`, else `passed`. A repeated test ID in one file, or a `time` that is missing, negative or not finite, stops the script with an error naming the file.

Summary (pure, frozen dataclasses):

- `Run(time: str, tier: str, commit: str, results: dict[str, Result])`, from the file name and its test cases.
- `summarise(runs: list[Run]) -> Summary`, where `Summary(slowest: dict[str, list[SlowTest]], pass_and_fail: list[tuple[str, str]])` and `SlowTest(test: str, median: float, recent_median: float | None)`.
- `slowest`: one key per tier present. Its value is the `SLOWEST_TESTS = 20` tests with the largest `median` (over that test's non-skipped results in the tier; a test with none is not listed), largest first, ties by test ID. For `recent_median`, take the tier's newest `RECENT_RUNS = 10` runs by `(time, commit)` (whether or not they contain the test), then the median of the test's non-skipped results in those runs, or `None` if there are none.
- `pass_and_fail`: every `(test, commit)` where the test has at least one `passed` and one `failed` result across that commit's runs, any tier, sorted.

Output: per tier, a heading naming the tier, then one line per slow test giving test ID, median and recent median in seconds. Then a line saying reports name `HEAD` even with uncommitted changes, so a pair may be code changed before commit rather than a flaky test, followed by the pairs.

Docs: in `docs/plan/pipeline-and-feedback.md`, the retro-ticket bullet gains a sentence: the retro reader runs `python3 scripts/test_timings.py` by hand and tickets slow or pass-and-fail tests worth fixing. In `scripts/README.md`, add a short section beside "Retro numbers".

Tests go in `tests/test_test_timings.py`, loading the script with `importlib.util.spec_from_file_location` as `tests/test_release_version.py` does. `TestScript` makes a temporary Git repository with one commit and runs the script by absolute path with that repository as working directory.

Out of scope: pruning old reports, changing what `make check` records, and adding this to `scripts/retro.py`.

## Acceptance Criteria

- [x] Running `python3 scripts/test_timings.py` in this worktree exits 0 and prints a `check` tier heading followed by at least one slow-test line; `docs/plan/pipeline-and-feedback.md` and `scripts/README.md` name the script
- [x] Property tests with Hypothesis in `tests/test_test_timings.py::TestSummarise`, over generated runs (tiers, times, commits, test IDs, seconds, outcomes): each tier's `slowest` has at most `SLOWEST_TESTS` entries, sorted by `median` descending, each `median` equal to `statistics.median` of that test's non-skipped seconds in the tier, and no unlisted test has a larger median than the last listed; each `recent_median` equals the median over the tier's newest `RECENT_RUNS` runs, or `None`; a `(test, commit)` pair is in `pass_and_fail` if and only if that test has both a `passed` and a `failed` result at that commit; shuffling the input runs gives the same `Summary`
- [x] `tests/test_test_timings.py::TestScript`: in a temporary Git repository with two reports in `.git/chitty/test-runs/` at one commit, where one test passes in one and fails in the other, running the script exits 0 and prints that test under the pass-and-fail list and the slowest test under its tier; adding a file named `notes.xml` makes it exit non-zero with `notes.xml` in the error

## Plan

Implement a read-only standard-library report parser and pure summary, with deterministic ordering for tied run timestamps; exercise properties, input errors and a real temporary Git repository, then document and run checks.

## Notes

### 2026-12-01T21:07:00Z calm-hazel-crane

Decided: runs tied on time and commit at the recent-run cutoff -> order by their results as a deterministic tiebreaker, because reports can share those fields and the summary must be invariant to input order.

### 2026-12-01T21:18:45Z daring-teal-puffin

Reviewed: implementation and complete diff checked; make check passed (1524 tests).
1: pass - python3 scripts/test_timings.py prints the check tier and slow tests; both documents name the script.
2: pass - TestSummarise property test passes in make check; on the merge base, copying the new test and running pytest -q tests/test_test_timings.py fails collection with FileNotFoundError for scripts/test_timings.py.
3: pass - TestScript passes in make check, including the two reports and invalid filename; the same merge-base test command fails collection because the script does not exist.

## Summary

Added a read-only JUnit timing and pass-and-fail summary with boundary validation, property and temporary-repository tests, and retro documentation. make check passed (1524 tests); running the script shows check timings. Without the new script, the new test suite fails collection with FileNotFoundError.

## History

- 2026-11-22T17:16:34Z plucky-umber-wren → backlog
- 2026-11-27T13:26:58Z youthful-ebony-adder: changed description
- 2026-11-30T20:30:00Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:44Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:23Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:07Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:35:16Z plan-loop: changed owner
- 2026-12-01T14:35:16Z plan-loop to-plan → planning
- 2026-12-01T14:36:09Z plan-loop: changed title, description
- 2026-12-01T14:36:18Z plan-loop: changed acceptance criteria
- 2026-12-01T14:36:18Z plan-loop planning → cold-read
- 2026-12-01T14:37:22Z plan-loop: changed description
- 2026-12-01T14:37:23Z plan-loop: changed acceptance criteria
- 2026-12-01T14:37:57Z plan-loop: changed description
- 2026-12-01T14:37:59Z plan-loop cold-read → planning
- 2026-12-01T14:38:00Z plan-loop planning → to-approve
- 2026-12-01T16:44:04Z plan-loop: changed description
- 2026-12-01T20:05:44Z human: changed owner
- 2026-12-01T20:05:44Z human to-approve → todo
- 2026-12-01T21:04:34Z calm-hazel-crane todo → doing
- 2026-12-01T21:07:00Z calm-hazel-crane: changed notes; wrote the plan
- 2026-12-01T21:10:43Z calm-hazel-crane: changed summary
- 2026-12-01T21:12:54Z calm-hazel-crane doing → review
- 2026-12-01T21:18:45Z daring-teal-puffin: changed notes; ticked acceptance criteria
- 2026-12-01T21:18:45Z daring-teal-puffin review → done
