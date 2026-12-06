---
title: 'Release version script: move to `src/chitty_dev/`'
status: done
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10287
  - TASK-10315
created: 2026-12-03
moved_from: TASK-ACG5B4
---

## Description

Move the release version logic into `src/chitty_dev/`, the package for tools used only to develop Chitty (added by `TASK-10287`, not shipped in the wheel). `tests/test_release_version.py` now loads the script by file path with `importlib`, and pyright does not check it.

- `git mv scripts/release_version.py src/chitty_dev/release_version.py`. Behaviour stays the same. Pyright is strict in `src`: annotate the lists `versions`, `paths`, `tickets` and `labelled`.
- `scripts/release.sh`: run `uv run python -m chitty_dev.release_version`.
- `tests/test_release_version.py`: import with `from chitty_dev import release_version`, run the module with `-m chitty_dev.release_version` in `run_script`, and delete `SCRIPT`.
- `tests/test_release_script.py`: stop copying `release_version.py`, and correct the comment above `FAKE_UV`. Its `PYTHONPATH` already names this checkout's `src`.

Waits on `TASK-10315`, which edits the same test file.

Out of scope: `release.sh` otherwise, `report_release_failure.py`, `watch_release.py`, and changing the tests' checks. No new property test: the code only moves, and existing tests cover it.

## Acceptance Criteria

- [x] `git ls-files scripts/release_version.py` and `git grep -nE 'importlib|scripts/release_version|"release_version.py"' -- tests/test_release_version.py tests/test_release_script.py scripts/release.sh` print nothing.
- [x] Regression tests: `tests/test_release_version.py` and `tests/test_release_script.py` pass, and `make check` passes.

## Plan

Move the release version script into chitty_dev, update its callers and tests to use module imports, then run formatting, regression tests and checks before committing.

## Notes

### 2026-12-06T05:00:21Z calm-quartz-yellowhammer

Reviewed: The move preserves the release version logic and updates its callers.
1: pass - `git ls-files scripts/release_version.py` and the specified `git grep` produced no output.
2: pass - `.venv/bin/pytest -q tests/test_release_version.py tests/test_release_script.py` passed 31 tests; `make check` passed.

## Summary

Moved the release version tool into chitty_dev and updated the release script and tests to use its module. Regression tests: 31 passed; make check passed. The old tracked path and specified references are absent.

## History

- 2026-12-03T23:21:22Z plan-loop → cold-read
- 2026-12-03T23:23:07Z plan-loop: changed description
- 2026-12-03T23:23:07Z plan-loop cold-read → planning
- 2026-12-03T23:23:15Z plan-loop planning → to-approve
- 2026-12-03T23:23:18Z plan-loop: renumbered from TASK-ACG5B4
- 2026-12-04T09:10:35Z human: changed owner
- 2026-12-04T09:10:35Z human to-approve → todo
- 2026-12-06T04:43:54Z calm-quartz-stoat todo → doing
- 2026-12-06T04:47:25Z calm-quartz-stoat: wrote the plan
- 2026-12-06T04:48:27Z calm-quartz-stoat: changed summary
- 2026-12-06T04:54:59Z calm-quartz-stoat: changed owner
- 2026-12-06T04:54:59Z calm-quartz-stoat doing → review
- 2026-12-06T05:00:21Z calm-quartz-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-06T05:00:21Z calm-quartz-yellowhammer review → done
