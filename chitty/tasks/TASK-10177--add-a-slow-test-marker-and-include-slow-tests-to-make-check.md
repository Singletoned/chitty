---
title: Add a `slow` test marker and `INCLUDE_SLOW_TESTS` to `make check`
status: backlog
labels:
  - epic:TASK-10152
priority: next
created: 2026-12-01
moved_from: TASK-J6VDFS
---

## Description

`make check` takes about 115 s on a 16-core machine, right at the 120-second agent shell timeout (`TASK-498`). Decided with the person, 2026-11-22 and 2026-12-01: `make check` will leave out tests marked `slow`, while CI, release and landing still run every test. Which tests to mark is `TASK-593`, once `TASK-10167`'s utility-against-time plot exists. This ticket builds the mechanism only and marks no tests.

Changes:

- `pyproject.toml`: add `[tool.pytest.ini_options]` registering a `slow` marker ("left out of `make check` unless `INCLUDE_SLOW_TESTS=1`"), with `--strict-markers` in `addopts` so a misspelt marker fails collection.
- `Makefile` `check`: add `-m 'not slow'` to the `pytest` line unless the make variable `INCLUDE_SLOW_TESTS` is `1` (command line or environment). Unset or empty means leave them out. Any other value stops `make check` with an error naming `INCLUDE_SLOW_TESTS` before any recipe runs, also under `make -j`: check it when the Makefile is read, only when `check` is in `$(MAKECMDGOALS)` (a prerequisite listed first is not enough; under `-j` the `npm ci` prerequisite still starts). `make install` and `make test` must not be affected; `make test` keeps running every test. Update the `check` `##` description.
- Run every test where `make check` is a gate: `make check INCLUDE_SLOW_TESTS=1` in `.github/workflows/check.yml`, `.github/workflows/release.yml`, `scripts/release.sh` and inside `scripts/check_linux.sh`.
- Docs: the `make check` bullet in `AGENTS.md` and the `make check` line in `README.md` (near line 333) say tests marked `slow` are left out and how to include them.

Landing uses `check = "make check"` from `chitty.toml`, which a ticket branch must not edit (`AGENTS.md`); `HUMAN-16` sets `landing_check` on `main`. Until tests are marked (`TASK-593`, which waits for `HUMAN-16`), nothing is left out, so landing is unaffected meanwhile.

Out of scope: marking tests (`TASK-593`) and `chitty.toml`.

No new test: build configuration, checked by the commands in the criteria with a temporary test file.

## Acceptance Criteria

- [ ] With a temporary `tests/test_slow_probe.py` (deleted afterwards, not committed) holding one `unittest.TestCase` whose only test is decorated `@pytest.mark.slow` and calls `self.fail()`: `make check` passes (the test is left out), and `make check INCLUDE_SLOW_TESTS=1` fails on that test. On `main` both fail
- [ ] `make check INCLUDE_SLOW_TESTS=yes` and `make -j2 check INCLUDE_SLOW_TESTS=yes` each exit non-zero with a message naming `INCLUDE_SLOW_TESTS` and print no `npm`, `ruff` or `pytest` output, while `make -n test INCLUDE_SLOW_TESTS=yes` exits 0; with the probe decorator changed to `@pytest.mark.slwo`, `uv run pytest tests/test_slow_probe.py` exits non-zero naming `slwo`
- [ ] `git grep -n 'make check' .github scripts/release.sh scripts/check_linux.sh` shows `INCLUDE_SLOW_TESTS=1` on every line that runs it (comments excepted)

## Notes

### 2026-12-03T19:32:08Z human

Sent back to backlog from planning. Planner's summary:

This ticket was split off `TASK-593` so the settled mechanism can go ahead before anyone decides which tests to mark. It registers a `slow` pytest marker with `--strict-markers` and makes `make check` leave marked tests out unless `INCLUDE_SLOW_TESTS=1`. Any other value is refused when the Makefile is read, before any recipe runs. CI, release, `scripts/release.sh` and `scripts/check_linux.sh` pass `INCLUDE_SLOW_TESTS=1`. It marks no tests, so nothing changes in practice until `TASK-593`.

## History

- 2026-12-01T20:10:23Z plan-loop → cold-read
- 2026-12-01T20:12:06Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:12:06Z plan-loop cold-read → to-approve
- 2026-12-01T20:12:39Z plan-loop: renumbered from TASK-J6VDFS
- 2026-12-03T19:32:08Z human: changed owner, notes
- 2026-12-03T19:32:08Z human to-approve → backlog
