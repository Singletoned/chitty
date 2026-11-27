---
title: Add a test result class that records each test's duration and outcome
status: dropped
depends_on:
  - TASK-597
created: 2026-11-22
---

## Description

Decided with the person, 2026-11-22: keep a history of how long each test takes, and whether it passed, across runs. Splitting slow tests out of `make check` is then a retro job that rests on data, and a test that fails only sometimes shows up as passing and failing at the same commit. No standard local tool does this for `unittest` (`pytest-monitor` is pytest-only; hosted services would send project data out), so record it ourselves. This ticket adds only the recorder; a separate ticket wires it into the `Makefile`, and a later one summarises the file.

`unittest-parallel` 1.8.6 takes `--result <module>.<class>`: it imports the module in the parent process (`unittest_parallel/main.py`, around line 104) and uses the class in each worker. Do not rely on `addDuration`: on Python 3.13 a skipped test returns before it is called. `startTest` and `stopTest` run for every test, skips included.

Add `tests/timing.py` with `TimingResult(unittest.TextTestResult)`. Every override calls `super()`.

- Environment, read when the module is imported: `TEST_TIMINGS_FILE` (the file to append to), `TEST_TIER` and `TEST_COMMIT`. If `TEST_TIMINGS_FILE` is unset, record nothing (plain `python -m unittest` and editor runs). If it is set and `TEST_TIER` or `TEST_COMMIT` is unset, raise at import with a message naming the missing variable; because the parent imports the module first, the run fails before any test starts. None of the names may start with `CHITTY_`, which `tests/__init__.py` deletes.
- `startTest`: note the test id as started and its `time.perf_counter()`.
- Outcome, kept per test id: `addSuccess` gives `pass`, `addFailure` `fail`, `addError` `error`, `addSkip` `skip`, `addExpectedFailure` `expected-fail`, `addUnexpectedSuccess` `unexpected-pass`. Subtests arrive through `addSubTest(test, subtest, err)`, where `err` is `None` for a passing subtest; a failing subtest leaves the parent with no `addSuccess`. For the parent: `error` if any subtest errored, else `fail` if any failed; a passing subtest never overwrites either. Tell failure from error with `issubclass(err[0], test.failureException)`.
- `stopTest`: append the record (below) with `seconds` from `perf_counter`.
- Test modules written by the tests are named `test_*.py`, matching `unittest-parallel`'s default `--pattern`.
- Record: one JSON object per line with `time` (`datetime.now(UTC).isoformat()`), `test` (`test.id()`), `seconds`, `outcome`, `tier` and `commit`. Create the file's parent directories with `os.makedirs(..., exist_ok=True)`, since several workers may race to create them. Write each line with a single `os.write` on a descriptor opened with `O_APPEND`, because several worker processes append at once.

Tests in `tests/test_timing_records.py` share one harness: write a test module into a fresh temporary directory `D` and run `[sys.executable, "-m", "unittest_parallel", "-s", D, "-t", D, "--level", "test", "--result", "tests.timing.TimingResult"]` with `cwd` at the repository root and `PYTHONPATH` set to it. Build the child environment from `os.environ` with `TEST_TIMINGS_FILE`, `TEST_TIER` and `TEST_COMMIT` removed, then set each one the case needs explicitly: `make check` itself will export them once the wiring ticket lands, and the child must not inherit them. `tests/__init__.py` also reads `TEST_TIER` to pick the Hypothesis profile; `check` is a registered profile, so setting it in the child is harmless. Unless a case says otherwise: `TEST_TIMINGS_FILE` in a temporary directory whose parent does not yet exist, `TEST_TIER=check`, `TEST_COMMIT=abc`.

To show the tests fail before the change, run them first against a stub `TimingResult` that only subclasses `unittest.TextTestResult`, and record the failures in a note; the stub is not a deliverable.

Out of scope: class and module fixture failures (`setUpClass`, `setUpModule` and their tear-downs). Under `--level test`, which the `Makefile` and this harness use, `unittest-parallel` never reports them (checked 2026-11-22: a raising `setUpClass` still gives `Ran 1 test` and `OK`); a separate bug ticket handles that. Also out of scope: the `Makefile` (a separate ticket), reading or summarising the file, the retro step, and rotating or trimming the file.

No property for outcomes: they are a fixed set, each case listed in the criteria and tested. Concurrent appends get a stress test rather than a property, because they need real worker processes.

## Acceptance Criteria

- [ ] A module `test_outcomes.py` with class `Cases` holding `test_pass` (calls `time.sleep(0.05)`), `test_fail` (`self.assertTrue(False)`), `test_error` (`raise RuntimeError`), a skipped `test_skip`, an `@unittest.expectedFailure` `test_expected` that fails and an `@unittest.expectedFailure` `test_unexpected` that passes gives exactly six lines; each line's `test` ends in `Cases.<name>` and its `outcome` is the one for that name: `pass`, `fail`, `error`, `skip`, `expected-fail` and `unexpected-pass` respectively. Each has a `seconds` float at least 0 (`test_pass` at least 0.05), `tier` `check`, `commit` `abc`, and a `time` that `datetime.fromisoformat` parses to a timezone-aware value with UTC offset zero
- [ ] Subtests, each in its own module with one test holding a two-step `self.subTest` loop, where a failing step is `self.assertTrue(False)` and an erroring step is `raise RuntimeError`: fail then pass gives `fail`; pass then fail gives `fail`; error then pass gives `error`; error then fail gives `error`; fail then error gives `error`. Each module gives exactly one line, whose `test` is the parent test's id
- [ ] Missing variables, on a module `test_ok.py` whose one test passes: with `TEST_TIMINGS_FILE` removed, the run exits 0, its output contains `Ran 1 test`, and no timings file exists; with `TEST_TIMINGS_FILE` set and `TEST_TIER` removed, and again with `TEST_COMMIT` removed, the run exits non-zero, its combined output names the missing variable and contains no `Ran ` line, and no timings file exists
- [ ] A stress test runs a generated module of 200 tests, each a passing method whose name is about 5000 characters (so each record is well over 4 KB), with the harness plus `-j 4` and the timings file's parent directory missing, and asserts the file has exactly 200 lines, every one parses as JSON, and the 200 test ids are distinct; `make check` passes

## Plan

Build the specified subprocess regression harness, verify it fails against a stub, implement the result recorder, then format and run checks.

## Notes

Runner error (agent): TASK-590 was unchanged; only committed changes are visible to `chitty run`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-590`

Planner, 2026-11-22: the suite moves to `pytest` (TASK-597). Rewrite this ticket after TASK-597 lands: record from a `pytest_runtest_logreport` hook in `tests/conftest.py` rather than a `unittest-parallel` result class. Fixture errors then arrive as ordinary reports, so the fixture cases can come back in scope. The runner's earlier error (agent made no change) needs no action.

Released 2026-11-27 to drop it, on the person's instruction.

## Summary

Dropped, decided with the person 2026-11-27: the suite now runs under `pytest`, whose `--junitxml` already records per-test durations and outcomes, so no custom recorder is needed. `TASK-591` saves those reports instead.

## History

- 2026-11-22T17:11:06Z plucky-umber-wren → planning
- 2026-11-22T17:11:14Z plucky-umber-wren planning → cold-read
- 2026-11-22T17:12:24Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T17:12:24Z plucky-umber-wren cold-read → planning
- 2026-11-22T17:12:27Z plucky-umber-wren planning → cold-read
- 2026-11-22T17:13:39Z plucky-umber-wren: changed acceptance criteria
- 2026-11-22T17:13:39Z plucky-umber-wren cold-read → planning
- 2026-11-22T17:13:41Z plucky-umber-wren planning → cold-read
- 2026-11-22T17:15:11Z plucky-umber-wren: changed title, dependencies, description, acceptance criteria
- 2026-11-22T17:15:11Z plucky-umber-wren cold-read → planning
- 2026-11-22T17:15:31Z plucky-umber-wren planning → cold-read
- 2026-11-22T17:16:16Z plucky-umber-wren: changed acceptance criteria
- 2026-11-22T17:16:16Z plucky-umber-wren cold-read → planning
- 2026-11-22T17:16:18Z plucky-umber-wren: changed owner
- 2026-11-22T17:16:18Z plucky-umber-wren planning → todo
- 2026-11-22T17:36:10Z intrepid-navy-zander todo → doing
- 2026-11-22T17:39:16Z intrepid-navy-zander: wrote the plan
- 2026-11-22T17:39:42Z intrepid-navy-zander: changed owner, notes
- 2026-11-22T17:39:42Z intrepid-navy-zander doing → planning
- 2026-11-22T18:40:06Z plucky-umber-wren: changed acceptance criteria
- 2026-11-22T18:40:08Z plucky-umber-wren planning → cold-read
- 2026-11-22T18:41:21Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T18:41:23Z plucky-umber-wren: replaced notes
- 2026-11-22T18:42:40Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T18:42:51Z plucky-umber-wren: changed acceptance criteria
- 2026-11-22T18:44:08Z plucky-umber-wren: changed description, acceptance criteria
- 2026-11-22T18:44:08Z plucky-umber-wren cold-read → todo
- 2026-11-22T18:45:32Z lively-ebony-crane todo → doing
- 2026-11-22T18:47:15Z lively-ebony-crane: wrote the plan
- 2026-11-22T18:48:24Z lively-ebony-crane: changed notes
- 2026-11-22T18:48:24Z lively-ebony-crane doing → error
- 2026-11-22T20:16:06Z plucky-umber-wren: changed dependencies
- 2026-11-22T20:16:06Z plucky-umber-wren error → planning
- 2026-11-22T20:16:08Z plucky-umber-wren: changed notes
- 2026-11-27T13:27:10Z youthful-ebony-adder: changed notes
- 2026-11-27T13:27:10Z youthful-ebony-adder planning → to-plan
- 2026-11-27T13:27:14Z youthful-ebony-adder: changed summary
- 2026-11-27T13:27:14Z youthful-ebony-adder to-plan → dropped
