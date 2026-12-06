---
title: Coverage per test in `make thorough`
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
created: 2026-12-03
moved_from: TASK-MGDHPR
---

## Description

`TASK-10167` needs to know which lines each test covers, to count lines only one test covers. `make thorough` records branch coverage, including subprocesses (`patch = ["subprocess"]` in `pyproject.toml`), but not which test ran each line.

Label each test's coverage with its JUnit test ID, `<classname>.<name>` as the JUnit report writes it, so `TASK-10167` can join coverage to the timings in `.git/chitty/test-runs/`. Build it from `item.nodeid` with `mangle_test_address` from `_pytest.junitxml`, which the report uses; `pyproject.toml` pins `pytest==9.2.0`.

Put the labelling in a helper in `tests/support.py`, for example `label_coverage(test_id)`:

- In-process: `coverage.Coverage.current().switch_context(test_id)`.
- Subprocesses: a child does not reread the config file. Coverage passes it the parent's config, serialised, in `COVERAGE_PROCESS_CONFIG`. So also set `cov.config.context = test_id` and `os.environ["COVERAGE_PROCESS_CONFIG"] = cov.config.serialize()`. A trial with coverage 7.17.2 showed child lines then carry the ID. Most slow tests start subprocesses, so this matters.
- With no coverage running (`make test`), `Coverage.current()` is `None` and the helper does nothing.

Call it from a `pytest_runtest_protocol` hook wrapper in `tests/conftest.py`: label before fixture setup, so fixtures such as `make_repo` copy the labelled environment and setup counts for the test. After teardown, put back the saved `COVERAGE_PROCESS_CONFIG` value (do not delete the key) and the empty context.

Out of scope: reading or reporting the contexts (`TASK-10167`), and changing `make test`.

No property test: this is process wiring with no pure core; the criterion tests it across a real child process.

## Acceptance Criteria

- [ ] `tests/test_coverage_contexts.py::test_subprocess_lines_carry_test_id`: in `tmp_path`, write a coverage config (`patch = subprocess`, `parallel = true`, `data_file` under `tmp_path`) and a script that calls the helper with ID `a`, starts a Python child, runs one line, then does the same with ID `b` without that line. Run `coverage run` on it with every `COVERAGE_*` variable removed from the environment and the repository root on `PYTHONPATH` (to import `tests.support`), so the suite's own coverage does not interfere, then `coverage combine`. `CoverageData.contexts_by_lineno` gives the child's lines both `a` and `b`, and the line run only after `a` gives `a` only.
- [ ] After `make thorough`, `CoverageData(".coverage")` read in the checkout has in `measured_contexts()` the JUnit ID of every test from `tests/test_review_merge.py` that passed in that run's report (the newest `thorough` report in `.git/chitty/test-runs/`).

## Notes

### 2026-12-06T17:42:41Z witty-silver-jay

Sent back to planning: its planning record was lost, so it never reached the approval page (decided with the person 2026-12-06).

## History

- 2026-12-03T10:59:45Z plan-loop → planning
- 2026-12-03T11:00:02Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:00:12Z plan-loop: changed acceptance criteria
- 2026-12-03T11:00:14Z plan-loop: changed description
- 2026-12-03T11:01:04Z plan-loop planning → cold-read
- 2026-12-03T11:02:33Z plan-loop: changed description, acceptance criteria
- 2026-12-03T11:02:33Z plan-loop cold-read → planning
- 2026-12-03T11:02:37Z plan-loop: changed acceptance criteria
- 2026-12-03T11:02:46Z plan-loop: changed acceptance criteria
- 2026-12-03T11:03:34Z plan-loop planning → cold-read
- 2026-12-03T11:05:08Z plan-loop cold-read → to-approve
- 2026-12-03T11:05:15Z plan-loop: renumbered from TASK-MGDHPR
- 2026-12-06T17:42:41Z witty-silver-jay: changed owner, notes
- 2026-12-06T17:42:41Z witty-silver-jay to-approve → to-plan
- 2026-12-06T17:50:53Z plan-loop: changed owner
- 2026-12-06T17:50:53Z plan-loop to-plan → planning
