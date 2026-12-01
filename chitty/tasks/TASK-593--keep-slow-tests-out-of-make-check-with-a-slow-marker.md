---
title: Keep slow tests out of `make check` with a `slow` marker
status: planning
labels:
  - epic:TASK-10152
priority: next
owner: plan-loop
depends_on:
  - TASK-10167
created: 2026-11-22
---

## Description

`make check` takes about 115 s on a 16-core machine (JUnit reports in `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/`), right at the 120-second agent shell timeout (`TASK-498`). Decided with the person, 2026-11-22: `make check` should be fast, and the split is rough at first and watched with the timing reports (`TASK-592`). CI, release and (after `HUMAN-16`) landing still run every test.

Rule for this first split: take the `*-check-*.xml` reports in that directory sorted by file name, up to and including `20261201T143132Z-check-c479c6068.xml`, and keep the newest 40 (fixed, so the set does not move while you work). Pool each test's non-skipped `<testcase>` `time` values across those 40 reports; the test is slow when their median is at least 3.0 s. Test ID is `classname` plus `.` plus `name`, for example `tests.test_edit_human.TestHumanEdit.test_error_to_done_matrix` (28 s, the slowest); `pytest` prints it as `tests/test_edit_human.py::TestHumanEdit::test_error_to_done_matrix`. On 2026-12-01 this gave 184 tests, all still collected, about 55% of the serial test time.

Changes:

- Mark each slow test with `@pytest.mark.slow` on its method (not its class). `pytest -m` deselects marked `unittest` methods (tried while planning).
- `pyproject.toml`: add `[tool.pytest.ini_options]` registering the `slow` marker, with `--strict-markers` in `addopts` so a misspelt marker fails collection.
- `Makefile` `check`: add `-m 'not slow'` to the `pytest` line unless the make variable `INCLUDE_SLOW_TESTS` is `1` (command line or environment). Unset or empty means leave them out. Any other value stops `make check` with an error naming `INCLUDE_SLOW_TESTS` before any other step, including the `node_modules/.bin/prettier` prerequisite (so check it in a prerequisite listed first, not in the recipe); `make install` and `make test` must not be affected. `make test` keeps running every test. Update the `check` `##` description.
- Run every test where `make check` is a gate: `make check INCLUDE_SLOW_TESTS=1` in `.github/workflows/check.yml`, `.github/workflows/release.yml`, `scripts/release.sh` and inside `scripts/check_linux.sh`.
- Docs: the `make check` bullet in `AGENTS.md` and the `make check` line in `README.md` (near line 333) say slow tests are left out and how to include them.

Landing uses `check = "make check"` from `chitty.toml`, which a ticket branch must not edit (`AGENTS.md`). `HUMAN-16` sets `landing_check` on `main` after this ticket lands; until then landing leaves slow tests out.

Out of scope: speeding up slow tests, a test that fails when an unmarked test is slow, and `chitty.toml`.

No new test: build configuration, checked by the commands in the criteria.

## Acceptance Criteria

- [ ] `uv run pytest --collect-only -q -m slow tests` lists exactly the tests the rule in the description selects (184 at planning; compare as `classname.name`); on `main` it selects none. Record the script you used to apply the rule in a note
- [ ] `make check` passes and its `pytest` summary reports as many `deselected` as criterion 1 lists; `make check INCLUDE_SLOW_TESTS=1` passes with no `deselected`; `make check INCLUDE_SLOW_TESTS=yes` exits non-zero with a message naming `INCLUDE_SLOW_TESTS` and runs no tests. Record the wall time of the first two in a note
- [ ] A temporary test file (deleted afterwards) with a test decorated `@pytest.mark.slwo` makes `uv run pytest <that file>` exit non-zero naming `slwo`; `git grep -n 'make check' .github scripts/release.sh scripts/check_linux.sh` shows `INCLUDE_SLOW_TESTS=1` on every line that runs it

## Notes

Person, 2026-12-01: a 3 s threshold or a time budget is arbitrary; choose tests by utility against time (`TASK-10167`) and keep basic coverage of every area in `make check` (not necessarily one test per file). Rewrite the selection rule once that view exists; the marker, `INCLUDE_SLOW_TESTS` and gate wiring stand.

## History

- 2026-11-22T17:16:36Z plucky-umber-wren → backlog
- 2026-11-22T18:39:14Z plucky-umber-wren: changed description
- 2026-11-22T20:16:10Z plucky-umber-wren: changed dependencies
- 2026-11-22T20:16:18Z plucky-umber-wren: changed notes
- 2026-11-30T20:30:01Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:46Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:25Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:09Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:38:30Z plan-loop: changed owner
- 2026-12-01T14:38:30Z plan-loop to-plan → planning
- 2026-12-01T14:40:25Z plan-loop: replaced notes; changed dependencies, description, acceptance criteria
- 2026-12-01T14:40:25Z plan-loop planning → cold-read
- 2026-12-01T14:41:34Z plan-loop: changed description
- 2026-12-01T14:41:34Z plan-loop cold-read → planning
- 2026-12-01T14:42:18Z plan-loop planning → to-approve
- 2026-12-01T15:09:47Z plan-loop: changed dependencies, notes
- 2026-12-01T15:09:47Z plan-loop to-approve → planning
