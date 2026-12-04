---
title: Use fewer subprocesses in the Hypothesis profile test
status: done
created: 2026-12-03
---

## Description

`tests/test_hypothesis_profile.py::test_examples_and_database` starts 18 Python processes: 6 cases (`CI` unset or set, times `TEST_TIER` unset, `check` or `thorough`), each with 2 probe runs (`PROBE`) and 1 database probe, all through `run_probe`. It takes about 3 s alone but about 19 s under parallel load.

It protects something real: `make test` must repeat exactly, and must not pick up Hypothesis's own `ci` profile when `CI` is set. Keep all 6 cases, but start one process per case: the probe script runs the `@given` probe twice in that process (defining the test function afresh each time, so each run has its own list) and prints one line of two words, `True` or `False`: whether the two runs drew the same examples, then whether `settings.default.database is None`. `check_tier` asserts both from that line. As now, the script runs `import tests` first, which loads the profile. A planner tried this: in one process, the unset and `check` tiers give the same examples twice and `thorough` gives different ones, with or without `CI`.

Scope: `PROBE`, `check_tier` and, if they become unused, helpers in `tests/test_hypothesis_profile.py`. Out of scope: changes to `tests/__init__.py` (criterion 2 edits it only temporarily), `test_unknown_tier_fails` and `test_deadline_is_disabled`.

No property test: the inputs are a fixed set of 6 cases, all listed and tested, and the behaviour lives in separate processes.

## Acceptance Criteria

- [x] `test_examples_and_database` starts 6 subprocesses, one per case: `check_tier` calls `run_probe` once and starts no other process. Check by counting calls, for example with a temporary print in `run_probe` under `pytest -s`.
- [x] The test still catches broken profiles. Each of these temporary changes to `tests/__init__.py` makes `.venv/bin/pytest tests/test_hypothesis_profile.py::test_examples_and_database` fail, as it does today: `derandomize=True` changed to `derandomize=False` in the `check` profile (fails the unset and `check` cases); `parent=DEFAULTS` removed from the `thorough` profile (fails the `thorough` case with `CI` set). Revert each, leaving `tests/__init__.py` unchanged.
- [x] Regression tests: `.venv/bin/pytest tests/test_hypothesis_profile.py` passes.

## Plan

Run a freshly defined Hypothesis probe twice per subprocess and report repeatability and database state together. Assert both outputs for all six cases, verify the subprocess count and both specified profile mutations, then run checks and hand off.

## Notes

### 2026-12-04T22:11:04Z upbeat-violet-gannet

Reviewed: All criteria passed.
1: pass - Wrapped run_probe while running pytest on test_examples_and_database: six calls, one for each tier and CI combination; check_tier starts no other process.
2: pass - Temporarily changed check derandomize to False and ran .venv/bin/pytest -q tests/test_hypothesis_profile.py::test_examples_and_database: unset and check subtests failed with and without CI. Removing thorough parent=DEFAULTS made the thorough CI subtest fail. Restored tests/__init__.py after both mutations.
3: pass - .venv/bin/pytest -q tests/test_hypothesis_profile.py: 3 passed, 6 subtests passed.

## Summary

Consolidated profile probes into six subprocesses. The profile test passes; temporary instrumentation counted six calls. Both requested profile mutations failed in the expected cases, and tests/__init__.py was restored. make check passed.

## History

- 2026-12-03T23:00:25Z zesty-jade-newt → to-plan
- 2026-12-04T09:31:52Z plan-loop: changed owner
- 2026-12-04T09:31:52Z plan-loop to-plan → planning
- 2026-12-04T09:32:41Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:32:41Z plan-loop planning → cold-read
- 2026-12-04T09:33:27Z plan-loop: changed acceptance criteria
- 2026-12-04T09:34:11Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:34:11Z plan-loop cold-read → planning
- 2026-12-04T09:34:14Z plan-loop planning → to-approve
- 2026-12-04T19:57:06Z human: changed owner
- 2026-12-04T19:57:06Z human to-approve → todo
- 2026-12-04T22:02:47Z zesty-amber-crane todo → doing
- 2026-12-04T22:04:50Z zesty-amber-crane: wrote the plan
- 2026-12-04T22:05:44Z zesty-amber-crane: changed summary
- 2026-12-04T22:07:30Z zesty-amber-crane: changed owner
- 2026-12-04T22:07:30Z zesty-amber-crane doing → review
- 2026-12-04T22:11:04Z upbeat-violet-gannet: changed notes; ticked acceptance criteria
- 2026-12-04T22:11:04Z upbeat-violet-gannet review → done
