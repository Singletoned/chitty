---
title: Coverage per test in `make thorough`
status: done
labels:
  - epic:TASK-10152
created: 2026-12-03
moved_from: TASK-MGDHPR
---

## Description

`TASK-10167` needs to know which lines each test covers, to count lines only one test covers. `make thorough` records branch coverage, including subprocesses (`patch = ["subprocess"]` in `pyproject.toml`), but not which test ran each line.

Label each test's coverage with its JUnit test ID, `<classname>.<name>` as the JUnit report writes it, so `TASK-10167` can join coverage to the timings in the reports. Build it as `".".join(mangle_test_address(item.nodeid))`, with `mangle_test_address` from `_pytest.junitxml` (it returns a list; the report uses it the same way). `pyproject.toml` pins `pytest==9.2.0` and `coverage==7.17.2`.

Put the labelling in a helper in `tests/support.py`, for example `label_coverage(test_id: str | None)`:

- In-process: `coverage.Coverage.current().switch_context(test_id)`.
- Subprocesses: a child does not reread the config file. Coverage passes it the parent's config, serialised, in `COVERAGE_PROCESS_CONFIG`. So also set `cov.config.context = test_id` and `os.environ["COVERAGE_PROCESS_CONFIG"] = cov.config.serialize()`. A trial with coverage 7.17.2 showed child lines then carry the ID. Most slow tests start subprocesses, so this matters.
- With no coverage running (`make test`), `Coverage.current()` is `None` and the helper does nothing.

Call it from a `pytest_runtest_protocol` hook wrapper in `tests/conftest.py`: label before fixture setup, so fixtures such as `make_repo` copy the labelled environment and setup counts for the test. After teardown, switch back to the empty context (`""`), set `cov.config.context` back to `None`, and restore `COVERAGE_PROCESS_CONFIG` to its saved value, or remove it if it was absent.

Out of scope: reading or reporting the contexts (`TASK-10167`), and changing `make test`.

No property test: this is process wiring with no pure core; criterion 1 tests it across a real child process.

## Acceptance Criteria

- [x] `tests/test_coverage_contexts.py::test_subprocess_lines_carry_test_id`: in `tmp_path`, write a coverage config (`branch`, `patch = subprocess`, `parallel = true`, `source` and `data_file` under `tmp_path`), a `child.py`, and a parent script. The parent calls the helper with `a`, runs `[sys.executable, "child.py", "a"]`, then calls it with `b` and runs `child.py` with `b`. `child.py` has one line run in both phases and one line run only when its argument is `a`. Run `sys.executable -m coverage run --rcfile=<config> parent.py` with every `COVERAGE_*` variable removed from the environment and the repository root on `PYTHONPATH` (to import `tests.support`), then `coverage combine` the same way. `CoverageData.contexts_by_lineno` for `child.py` gives the shared line `{a, b}` and the `a`-only line `{a}`.
- [x] After `make thorough`, take the newest `thorough` report in the `chitty/test-runs/` directory under `git rev-parse --path-format=absolute --git-common-dir`. Every `<testcase>` from `tests/test_review_merge.py` with no `failure`, `error` or `skipped` child has its `classname + "." + name` in `measured_contexts()` of `CoverageData(".coverage")` read in the checkout where `make thorough` ran (every test in that file runs `chitty` code through its fixtures).

## Plan

Add a coverage context helper and a protocol hook that labels setup through teardown and restores the subprocess environment. Exercise propagation with a real coverage subprocess, then run thorough and verify JUnit IDs against measured contexts.

## Notes

### 2026-12-06T20:38:57Z plucky-jade-zander

The new subprocess test failed before implementation because label_coverage was missing, and passed afterward. make thorough had five unrelated property failures; coverage combine was run manually because make stopped before combining. All 34 successful review-merge JUnit IDs were present in measured contexts. Reported the property failures as a suggestion.

### 2026-12-06T20:51:39Z sunny-white-dormouse

Reviewed:
1: pass - `.venv/bin/pytest -q tests/test_coverage_contexts.py::test_subprocess_lines_carry_test_id` passed; the same test in a temporary merge-base worktree failed with `ImportError: cannot import name 'label_coverage'`.
2: pass - Ran `make thorough`, then `.venv/bin/coverage combine` and compared the newest thorough JUnit report against `.coverage`: all 34 successful review-merge test IDs were present. Thorough stopped before its own combine with six unrelated failures (formatter, owner clearing, display path, and inbox property tests); the worker already reported the property failures. `make check` passed.

## Summary

Added JUnit-aligned coverage contexts across test setup, execution, teardown and child processes. Focused subprocess test and make check pass; all 34 successful review-merge test IDs were verified in combined coverage. make thorough encountered five unrelated property failures, recorded as a suggestion.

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
- 2026-12-06T17:51:29Z plan-loop planning → cold-read
- 2026-12-06T17:53:08Z plan-loop: changed description, acceptance criteria
- 2026-12-06T17:53:08Z plan-loop cold-read → planning
- 2026-12-06T17:53:14Z plan-loop: replaced notes
- 2026-12-06T17:53:14Z plan-loop planning → cold-read
- 2026-12-06T17:54:03Z plan-loop: changed acceptance criteria
- 2026-12-06T17:54:03Z plan-loop cold-read → planning
- 2026-12-06T17:54:05Z plan-loop planning → to-approve
- 2026-12-06T18:26:02Z human: changed owner
- 2026-12-06T18:26:02Z human to-approve → todo
- 2026-12-06T20:28:41Z plucky-jade-zander todo → doing
- 2026-12-06T20:30:59Z plucky-jade-zander: wrote the plan
- 2026-12-06T20:38:57Z plucky-jade-zander: changed notes, summary
- 2026-12-06T20:40:50Z plucky-jade-zander: changed owner
- 2026-12-06T20:40:50Z plucky-jade-zander doing → review
- 2026-12-06T20:51:39Z sunny-white-dormouse: changed notes; ticked acceptance criteria
- 2026-12-06T20:51:39Z sunny-white-dormouse review → done
