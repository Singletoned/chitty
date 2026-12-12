---
title: 'Test timings scripts: move to `src/chitty_dev/`'
status: todo
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10287
  - TASK-10167
created: 2026-12-03
moved_from: TASK-FNAC7Z
---

## Description

`scripts/test_timings.py` and `scripts/test_utility.py` hold tested logic, but pyright does not check them, `tests/test_test_timings.py` and `tests/test_test_utility.py` load them by file path, and `test_utility.py` finds `test_timings` only because the scripts folder is on `sys.path`. Move both into the development package `src/chitty_dev/` (added by `TASK-10287`), as `TASK-10318` did for `release_version.py`.

- `git mv` both files into `src/chitty_dev/`, keeping their names. Behaviour stays the same.
- In `test_utility.py`, import `read_run` from `chitty_dev.test_timings`.
- Pyright is strict in `src` and reports 6 errors in the moved files: `dict` and `list` values without known types (`test_timings.py` lines 74 and 114, `test_utility.py` lines 82–110). Fix them with type annotations only.
- `tests/test_test_timings.py`: import the module with `from chitty_dev import test_timings`, drop `SCRIPT` and the `importlib` loading, run `[sys.executable, "-m", "chitty_dev.test_timings"]`, and name the module in the docstring of `test_reports_and_bad_filename`.
- `tests/test_test_utility.py`: drop `load_script` and the `sys.path` insert, import both modules from `chitty_dev`, and run `[sys.executable, "-m", "chitty_dev.test_utility"]`. Keep all checks as they are.
- Give the commands as `.venv/bin/python -m chitty_dev.test_timings` and `.venv/bin/python -m chitty_dev.test_utility` in `scripts/README.md` (sections "Test utility" and "Test timings") and in `docs/plan/pipeline-and-feedback.md` (the retro reader bullet).

No new property test: the code only moves, and the existing tests, including their property tests, cover it.

Out of scope: renaming the modules, changing any report output, and new tests.

## Acceptance Criteria

- [ ] `git ls-files scripts/test_timings.py scripts/test_utility.py` and `git grep -n 'scripts/test_timings\|scripts/test_utility\|load_script' -- tests scripts src docs` print nothing.
- [ ] `.venv/bin/python -m chitty_dev.test_timings` exits 0 when run from the repository after `make test` has saved a report.
- [ ] Regression tests: `.venv/bin/pytest tests/test_test_timings.py tests/test_test_utility.py` passes, and `make check` passes.

## History

- 2026-12-03T23:21:24Z plan-loop → backlog
- 2026-12-03T23:23:18Z plan-loop: renumbered from TASK-FNAC7Z
- 2026-12-11T23:37:47Z witty-amber-marten: changed notes
- 2026-12-11T23:37:47Z witty-amber-marten backlog → to-plan
- 2026-12-12T12:06:59Z plan-loop: changed owner
- 2026-12-12T12:06:59Z plan-loop to-plan → planning
- 2026-12-12T12:07:44Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T12:07:54Z plan-loop: changed acceptance criteria
- 2026-12-12T12:07:55Z plan-loop planning → cold-read
- 2026-12-12T12:08:14Z plan-loop: cold read
- 2026-12-12T12:08:15Z plan-loop cold-read → planning
- 2026-12-12T12:08:22Z plan-loop: changed description
- 2026-12-12T12:08:22Z plan-loop planning → to-approve
- 2026-12-12T15:05:04Z human to-approve → todo
- 2026-12-12T17:05:57Z lively-bronze-quail: changed owner
