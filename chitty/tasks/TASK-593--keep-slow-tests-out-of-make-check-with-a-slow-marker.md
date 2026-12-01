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

`make check` takes about 115 s on a 16-core machine (JUnit reports in `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/`), right at the 120-second agent shell timeout (`TASK-498`). Decided with the person, 2026-11-22: `make check` should be fast, and CI, release and (after `HUMAN-16`) landing still run every test.

Which tests leave `make check` is not settled. Decided with the person, 2026-12-01:

- No fixed time threshold and no time budget: both are arbitrary. The aim is to stop wasting time, not to fit a slot.
- Choose by utility against median run time, from `TASK-10167`'s plot. Utility combines failures a test caught on changed code (needs `TASK-10169`'s working-tree hash) and lines only that test covers. Slow, low-utility tests leave `make check`; useful tests stay even when slow.
- Every area keeps basic coverage in `make check`, though not necessarily one test per file.
- Speeding up and deleting tests is `TASK-10168`, not this ticket.

Evidence from 2026-12-01, over the 40 newest `check` reports up to `20261201T143132Z-check-c479c6068.xml` (1487 tests, about 1632 s run one after another): times spread smoothly with no natural cut (918 tests under 0.5 s; 261 at 0.5–2 s; 124 at 2–3 s; 130 at 3–5 s; 54 over 5 s). Near any cut, time is mostly noise: 170 of the 194 tests with a median of 2–4 s fell on both sides of 3 s across runs. The slow tests are mostly `chitty run` tests against real Git (`tests/test_next.py`, `tests/test_review_merge.py`, the repair and rebase tests), and slow tests failed more often than fast ones (66 of 168 against 147 of 1333), so a pure time cut would drop useful tests. A 3 s cut would also have emptied `tests/test_command_timeout.py`, `tests/test_run_progress.py`, `tests/test_run_return_to_planning.py`, `tests/test_ticket_placement_reads.py` and `tests/test_ref_snapshot.py`.

The mechanism is settled and does not depend on the selection:

- Mark each chosen test with `@pytest.mark.slow` on its method (not its class). `pytest -m` deselects marked `unittest` methods (tried while planning).
- `pyproject.toml`: add `[tool.pytest.ini_options]` registering the `slow` marker, with `--strict-markers` in `addopts` so a misspelt marker fails collection.
- `Makefile` `check`: add `-m 'not slow'` to the `pytest` line unless the make variable `INCLUDE_SLOW_TESTS` is `1` (command line or environment). Unset or empty means leave them out. Any other value stops `make check` with an error naming `INCLUDE_SLOW_TESTS` before any other step, including the `node_modules/.bin/prettier` prerequisite (so check it in a prerequisite listed first, not in the recipe); `make install` and `make test` must not be affected. `make test` keeps running every test. Update the `check` `##` description.
- Run every test where `make check` is a gate: `make check INCLUDE_SLOW_TESTS=1` in `.github/workflows/check.yml`, `.github/workflows/release.yml`, `scripts/release.sh` and inside `scripts/check_linux.sh`.
- Docs: the `make check` bullet in `AGENTS.md` and the `make check` line in `README.md` (near line 333) say slow tests are left out and how to include them.

Landing uses `check = "make check"` from `chitty.toml`, which a ticket branch must not edit (`AGENTS.md`). `HUMAN-16` sets `landing_check` on `main` after this ticket lands; until then landing leaves slow tests out.

Before `todo`: once `TASK-10167` exists, agree the selection with the person and write the list (or a rule that reproduces it) into this ticket, then fix criterion 1.

Out of scope: speeding up or deleting tests (`TASK-10168`), a test that fails when an unmarked test is slow, and `chitty.toml`.

No new test: build configuration, checked by the commands in the criteria.

## Acceptance Criteria

- [ ] To settle after `TASK-10167`: `uv run pytest --collect-only -q -m slow tests` lists exactly the agreed selection; on `main` it selects none
- [ ] `make check` passes and its `pytest` summary reports as many `deselected` as criterion 1 lists; `make check INCLUDE_SLOW_TESTS=1` passes with no `deselected`; `make check INCLUDE_SLOW_TESTS=yes` exits non-zero with a message naming `INCLUDE_SLOW_TESTS` and runs no tests. Record the wall time of the first two in a note
- [ ] A temporary test file (deleted afterwards) with a test decorated `@pytest.mark.slwo` makes `uv run pytest <that file>` exit non-zero naming `slwo`; `git grep -n 'make check' .github scripts/release.sh scripts/check_linux.sh` shows `INCLUDE_SLOW_TESTS=1` on every line that runs it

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
- 2026-12-01T16:16:54Z plan-loop: replaced notes; changed description, acceptance criteria
