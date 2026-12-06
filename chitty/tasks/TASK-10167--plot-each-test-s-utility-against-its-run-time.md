---
title: Plot each test's utility against its run time
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10169
  - TASK-10271
  - TASK-10270
created: 2026-12-01
moved_from: TASK-ES3JF5
---

## Description

Show how useful each test is against its median run time, to choose which slow tests leave `make test` (`TASK-593`). `TASK-10270` adds the two scores, `caught_failures(runs)` and `unique_lines(contexts_by_line)`, to `scripts/test_utility.py`; this ticket draws them.

In `scripts/test_utility.py`, add:

- `render(points) -> str`, where each point is `Point(test: str, median: float, caught: Fraction, unique: int)`: one HTML page with no library or network use. Two SVG scatter plots with median seconds on a log x axis (medians below a module constant `MIN_SECONDS = 0.001` are drawn at it), one for caught failures and one for unique lines. Each point has an SVG `<title>` whose first line is the test ID and whose next lines give its numbers. Below them, a table of every test, slowest first, ties by test ID. Escape all text with `html.escape`: parametrised test IDs can hold `<`, `&` and quotes.
- `main`, run as `.venv/bin/python scripts/test_utility.py` (it needs `coverage`). It reads every report in `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/` with `read_run` and passes them all to `caught_failures`. It reads `.coverage` from the current directory: written by `make thorough`, with per-test contexts from `TASK-10271`. Build `contexts_by_line` from `CoverageData.contexts_by_lineno` for each of `measured_files()`. Make one point per test with a non-skipped result in a `check`-tier report (`make test` writes these), at its median over those results (`statistics.median`, as `scripts/test_timings.py` does); tests missing from either score get 0. Write `tmp/test-utility.html`, creating `tmp/`, and print the path. Exit non-zero with an error naming the absolute path if `.coverage` is missing or has no non-empty context.

Add a "Test utility" section to `scripts/README.md`. When done, run `make thorough`, then the script, and name the page in the summary.

Out of scope: choosing or marking tests, recording new data, and moving the scripts (`TASK-10320`).

## Acceptance Criteria

- [ ] `tests/test_test_utility.py::test_render_properties` (Hypothesis property; vary lists of `Point` with unique one-line test IDs that may contain `<`, `&` and quotes, medians from 0 up, and scores from 0 up): parsed with `html.parser`, each test ID is the first line of exactly two SVG `<title>` elements, and the table rows list the tests in order of median, slowest first, ties by test ID.
- [ ] `tests/test_test_utility.py::test_writes_page`: in a temporary Git repository holding two `check` reports with tree hashes and no skipped results, and a `.coverage` written with the `CoverageData` API (`set_context` with the reports' `<classname>.<name>` IDs, `add_lines`), running the script with `sys.executable` from the repository root prints the page path and writes `tmp/test-utility.html`, where each test ID in the reports is the first line of exactly two SVG `<title>` elements. With `.coverage` removed, and again with only the empty context in it, the script exits non-zero and the error names the absolute `.coverage` path.

## Plan

Fix the reviewed logarithmic axis mismatch by deriving its right label from the actual plotted range; add a regression test for sub-decade and wider ranges, verify it fails before the fix, then format, check and hand off.

## Notes

### 2026-12-06T21:09:03Z nimble-fawn-yellowhammer

make thorough failed: six unrelated tests, including owner clearing, display path, inbox isolation and formatter properties; 1776 passed. It stopped before coverage combine. Combined remaining coverage shards manually and generated the page; shards included older runs, so scores may be stale. Suggested fixes separately.

### 2026-12-06T21:11:46Z nimble-fawn-yellowhammer

Review transition was interrupted after 120 seconds while running configured make check test; status remains doing. Not rerunning after the thorough property failures.

### 2026-12-06T21:18:34Z mellow-teal-zander

Review failed (work): The logarithmic axis labels can misrepresent plotted times.
1: pass - .venv/bin/python -m pytest tests/test_test_utility.py::test_render_properties -q passes; applying the test to merge-base fails with missing Point/render.
2: pass - .venv/bin/python -m pytest tests/test_test_utility.py::test_writes_page -q passes; applying the test to merge-base fails because no page path is printed.
defect: fail - plot([Point("a", 0.002, Fraction(0), 0)], "unique", "Unique") puts the point at cx=260.72 while labeling the right edge at cx=750 as 0.002 s; the axis range is forced to one decade but its right label uses the smaller data maximum. Label the actual right edge or scale points to the labeled maximum, and cover sub-decade ranges.

### 2026-12-06T21:22:39Z witty-hazel-otter

Regression test test_plot_axis_matches_point_positions failed before the fix: 0.002 seconds was plotted at 260.72 while the labelled endpoint implied 750. It passes after the fix.

### 2026-12-06T21:28:31Z sunny-silver-lapwing

Reviewed: The previously reported logarithmic axis mismatch is fixed; the axis-position regression test passes. The worker reported that make thorough failed in six unrelated tests, so the generated page uses potentially stale combined coverage.
1: pass - .venv/bin/python -m pytest tests/test_test_utility.py -q: 5 passed; applying the test file to the merge base and running test_render_properties failed with missing Point/render.
2: pass - the same focused run passed test_writes_page; at the merge base it failed because stdout was empty instead of the page path.

## Summary

Added standalone test utility plots and table, report and coverage ingestion, and property and subprocess tests. Fixed the reviewed logarithmic axis label and verified its regression test failed before the fix. Page: tmp/test-utility.html. make check and focused tests pass. Earlier make thorough failed in six unrelated tests; the page uses manually combined coverage shards including older data.

## History

- 2026-12-01T15:09:37Z plan-loop → to-plan
- 2026-12-01T15:09:45Z plan-loop: changed description
- 2026-12-01T15:09:49Z plan-loop: renumbered from TASK-ES3JF5
- 2026-12-01T15:16:51Z plan-loop: changed dependencies, notes
- 2026-12-03T10:57:19Z plan-loop: changed owner
- 2026-12-03T10:57:19Z plan-loop to-plan → planning
- 2026-12-03T11:00:32Z plan-loop: replaced notes; changed dependencies, description, acceptance criteria
- 2026-12-03T11:00:47Z plan-loop: changed description
- 2026-12-03T11:00:54Z plan-loop: changed description
- 2026-12-03T11:01:06Z plan-loop planning → cold-read
- 2026-12-03T11:03:01Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:03:01Z plan-loop cold-read → planning
- 2026-12-03T11:03:25Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-03T11:03:42Z plan-loop planning → cold-read
- 2026-12-03T11:04:43Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:04:43Z plan-loop cold-read → planning
- 2026-12-03T11:04:47Z plan-loop: changed acceptance criteria
- 2026-12-03T11:04:58Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:05:13Z plan-loop planning → to-approve
- 2026-12-06T17:42:34Z witty-silver-jay: changed owner, notes
- 2026-12-06T17:42:34Z witty-silver-jay to-approve → to-plan
- 2026-12-06T17:42:57Z plan-loop: changed owner
- 2026-12-06T17:42:57Z plan-loop to-plan → planning
- 2026-12-06T17:44:08Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-06T17:44:08Z plan-loop planning → cold-read
- 2026-12-06T17:45:09Z plan-loop: changed description, acceptance criteria
- 2026-12-06T17:45:09Z plan-loop cold-read → planning
- 2026-12-06T17:45:12Z plan-loop planning → to-approve
- 2026-12-06T18:25:51Z human: changed owner
- 2026-12-06T18:25:51Z human to-approve → todo
- 2026-12-06T20:56:44Z nimble-fawn-yellowhammer todo → doing
- 2026-12-06T20:59:02Z nimble-fawn-yellowhammer: wrote the plan
- 2026-12-06T21:09:03Z nimble-fawn-yellowhammer: changed notes, summary
- 2026-12-06T21:11:46Z nimble-fawn-yellowhammer: changed notes
- 2026-12-06T21:14:41Z nimble-fawn-yellowhammer: changed owner
- 2026-12-06T21:14:41Z nimble-fawn-yellowhammer doing → review
- 2026-12-06T21:18:34Z mellow-teal-zander: changed notes
- 2026-12-06T21:18:34Z mellow-teal-zander review → doing
- 2026-12-06T21:21:54Z witty-hazel-otter: wrote the plan
- 2026-12-06T21:22:39Z witty-hazel-otter: changed notes
- 2026-12-06T21:22:53Z witty-hazel-otter: changed summary
- 2026-12-06T21:24:54Z witty-hazel-otter: changed owner
- 2026-12-06T21:24:54Z witty-hazel-otter doing → review
- 2026-12-06T21:28:31Z sunny-silver-lapwing: changed notes
- 2026-12-06T21:28:31Z sunny-silver-lapwing review → done
