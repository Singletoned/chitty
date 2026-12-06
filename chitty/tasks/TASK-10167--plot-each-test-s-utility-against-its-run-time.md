---
title: Plot each test's utility against its run time
status: todo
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
