---
title: Make `chitty init --autocommit` report a missing `git` without a traceback
status: done
created: 2026-11-19
---

## Description

Running `chitty init --autocommit` when `git` is missing from `PATH` prints a raw `FileNotFoundError` traceback instead of a clean Chitty error. `init_repo` (`src/chitty/store.py`) calls `git.require_clean(directory)` before writing any files, which calls `_git` (`src/chitty/git.py`), and neither translates a missing `git` binary into `ChittyError`.

### Scope

- In `src/chitty/git.py`, update `require_clean(root: Path)` to catch `FileNotFoundError` from `_git(root, "status", "--porcelain", "--no-renames")`. If `root.is_dir()` is true, raise `` ChittyError("cannot confirm a clean Git working tree: `git` was not found on PATH") `` chained from the `FileNotFoundError`. Otherwise re-raise `FileNotFoundError` so a missing working directory is not reported as a missing `git` binary.
- `init_repo` (`src/chitty/store.py`) calls `git.require_clean` before touching any file when `enable_autocommit` is true, and `cli` (`src/chitty/cli.py`) converts `ChittyError` into a clean exit-1 error without a traceback. Note that `chitty init` reads `Path.cwd()` (not `CHITTY_ROOT`), so CLI tests must `chdir` into each target directory.
- Add tests in `tests/test_no_git_installed.py` on `TestGitUnavailableHelpers`. Example tests suit this change because it wraps one external-process `FileNotFoundError` boundary across a small fixed set of cases with no pure core.

### Out of scope

- Changing `_git` globally (callers such as `git.move` and `git.has_local_branch` catch `ChittyError` and should not silently treat a missing `git` binary as an untracked file or absent branch).
- Changing `Repo._prepare_write`, `git.is_repository`, `git.is_linked_worktree`, `git.trailer_commits`, or plain `chitty init` when `autocommit = false`.

## Acceptance Criteria

- [x] `tests.test_no_git_installed.TestGitUnavailableHelpers.test_require_clean_reports_missing_git_and_preserves_missing_cwd` verifies that with `PATH` pointing to an empty directory, `git.require_clean(self.root)` raises `ChittyError` naming `git` and `PATH`, while `git.require_clean(self.root / "missing")` still raises `FileNotFoundError`.
- [x] `tests.test_no_git_installed.TestGitUnavailableHelpers.test_init_autocommit_reports_missing_git_without_traceback` uses `chdir` to invoke `chitty init --autocommit` with `PATH` set to an empty directory in both a plain directory and a Git repository directory, confirming exit code 1 via `SystemExit(1)` with `git` and `PATH` in output, no traceback, and no files created or modified. Regression tests: `make check` passes.

## Plan

Add focused helper and CLI tests for missing Git and missing working directories; verify they fail before the fix. Translate the missing executable at require_clean only, then format, run checks, commit, and hand off for review.

## Notes

Before the fix, both new tests failed: require_clean raised FileNotFoundError and both init directory cases returned FileNotFoundError instead of SystemExit(1).

Reviewed:
1: pass - make check passes; applying the new test to the merge base and running pytest on test_require_clean_reports_missing_git_and_preserves_missing_cwd fails with FileNotFoundError for git.
2: pass - make check passes (1454 tests); running test_init_autocommit_reports_missing_git_without_traceback with the new test on the merge base fails both directory subtests because FileNotFoundError replaces SystemExit.

## Summary

Translated missing Git into a clean error at require_clean while preserving missing-directory errors. Added helper and init coverage for plain and Git directories; verified both tests fail before the fix and make check passes.

## History

- 2026-11-19T09:10:49Z lively-quartz-crane → backlog
- 2026-11-29T09:15:21Z zesty-teal-gannet backlog → planning
- 2026-11-29T09:16:12Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T09:16:12Z zesty-teal-gannet planning → cold-read
- 2026-11-29T09:18:59Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T09:18:59Z zesty-teal-gannet cold-read → planning
- 2026-11-29T09:19:16Z zesty-teal-gannet planning → cold-read
- 2026-11-29T09:21:14Z zesty-teal-gannet cold-read → planning
- 2026-11-29T09:21:31Z zesty-teal-gannet planning → todo
- 2026-11-29T09:25:41Z sunny-ebony-falcon todo → doing
- 2026-11-29T09:29:04Z sunny-ebony-falcon: wrote the plan
- 2026-11-29T09:29:26Z sunny-ebony-falcon: changed notes
- 2026-11-29T09:34:12Z sunny-ebony-falcon: changed summary; ticked acceptance criteria
- 2026-11-29T09:36:36Z sunny-ebony-falcon doing → review
- 2026-11-29T09:42:02Z jolly-umber-wren: changed notes
- 2026-11-29T09:42:02Z jolly-umber-wren review → done
