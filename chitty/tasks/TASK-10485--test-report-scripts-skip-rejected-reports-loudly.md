---
title: 'Test report scripts: skip rejected reports loudly'
status: todo
labels:
  - epic:TASK-10152
priority: low
created: 2026-12-12
moved_from: TASK-ZFWJH6
---

## Description

`scripts/test_utility.py` and `scripts/test_timings.py` stop with a `ValueError` when any one saved report in `.git/chitty/test-runs/` is rejected by `read_run` (in `scripts/test_timings.py`). Today one report of 1928, `20261211T092830Z-check-f3b19a591-98068cec119240ef675eb93499661b9adabf60f1.xml`, holds 16 `<testcase>` elements with no `classname` or `name` (an interrupted or crashed `pytest -n auto` run, written by pytest's own JUnit writer), so neither script runs at all.

Change: both scripts skip any report `read_run` rejects and print one message per skipped file on stderr, naming the file and `read_run`'s reason. They still exit 0 and summarise the remaining reports. This applies to every `read_run` rejection, including a file with an unexpected name such as `notes.xml`.

- Add `read_runs(paths: Iterable[pathlib.Path]) -> tuple[list[Run], list[str]]` to `scripts/test_timings.py`: it returns the runs it could read, in input order, and, also in input order, one message per rejected path: `str()` of the `ValueError` that `read_run` raised, which already starts with the path and gives the reason. Keep it free of printing so tests can call it directly.
- Both `main()` functions call it on `sorted(directory.glob("*.xml"))` and print each message to stderr.
- Keep `read_run` itself strict; do not change its checks.

Out of scope: stopping pytest writing such reports (its JUnit writer is not ours), deleting bad reports, and the missing-directory and coverage-file errors, which stay fatal.

## Acceptance Criteria

- [ ] `tests/test_test_timings.py::test_read_runs_properties` (new, Hypothesis): for any list of report files mixing valid reports with rejected ones (the bodies in `test_invalid_reports`, and a bad filename), `read_runs` returns exactly `read_run` of the valid paths in input order, and messages equal to `str()` of each rejected path's `read_run` error, in input order.
- [ ] `tests/test_test_timings.py::test_invalid_reports` and the `notes.xml` part of `tests/test_test_timings.py::test_reports_and_bad_filename` are changed to expect exit 0, the bad file's `read_run` error text on stderr, and a valid report's test still in stdout.
- [ ] `tests/test_test_utility.py::test_writes_page` adds one rejected report and expects exit 0, its `read_run` error text on stderr, and the page still written with both tests.

## History

- 2026-12-12T11:17:55Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:56Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:14Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:14Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZFWJH6
- 2026-12-12T12:17:59Z plan-loop: changed owner
- 2026-12-12T12:17:59Z plan-loop to-plan → planning
- 2026-12-12T12:19:13Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T12:19:18Z plan-loop planning → cold-read
- 2026-12-12T12:19:39Z plan-loop: cold read
- 2026-12-12T12:19:40Z plan-loop cold-read → planning
- 2026-12-12T12:19:48Z plan-loop: changed description, acceptance criteria
- 2026-12-12T12:19:49Z plan-loop: changed acceptance criteria
- 2026-12-12T12:19:50Z plan-loop: changed acceptance criteria
- 2026-12-12T12:19:51Z plan-loop planning → cold-read
- 2026-12-12T12:20:11Z plan-loop: cold read
- 2026-12-12T12:20:12Z plan-loop cold-read → planning
- 2026-12-12T12:20:15Z plan-loop: changed title
- 2026-12-12T12:20:15Z plan-loop planning → to-approve
- 2026-12-14T18:24:16Z zesty-ochre-toad: changed owner
- 2026-12-14T21:10:18Z human to-approve → todo
