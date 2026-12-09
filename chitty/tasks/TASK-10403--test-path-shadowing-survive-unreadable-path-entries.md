---
title: 'Test PATH shadowing: survive unreadable PATH entries'
status: done
created: 2026-12-07
moved_from: TASK-HXSYYD
---

## Description

`path_without_executables` in `tests/support.py` hides the host's `pi`, `claude` and `codex` from tests by replacing each `PATH` directory that holds one of them with a shadow directory (`_shadow_directory`). `isolated_environ` calls it, so every test using the `repo` or `cli` fixture depends on it.

Both functions use `pathlib` checks (`is_dir`, `exists`, `is_symlink`, `iterdir`) that raise `PermissionError` on Python 3.12 and 3.13 when a path cannot be read or `stat()`ed, so setup fails for every fixture-using test. Examples: a `PATH` entry inside a directory without search permission; a sandbox that denies `stat` on `~/.local/bin/claude`; a directory with mode `0111` (search but no list) or `0444` (list but no search).

Change:

- In `path_without_executables`, keep the entry unchanged when it is empty or `os.path.isdir(entry)` is `False` (`isdir` returns `False` on any `OSError`; nothing in such a path is reachable anyway).
- Otherwise call `os.listdir(entry)`. If it raises `PermissionError`, drop the entry from `PATH`: it cannot be shadowed, and an agent in it might still run. Add a one-line comment saying why.
- If the listing contains an agent name, shadow the directory as now. This also covers broken symlinks and names that cannot be `stat()`ed, which are then hidden for certain.
- In `_shadow_directory`, use `os.path.isdir(entry)` instead of `entry.is_dir()` for `target_is_directory`.

Test: extend the Hypothesis property test `tests/test_fixtures.py::test_path_without_executables` to also generate unreadable `PATH` entries: a directory of names (executable files, as now) with mode `0o000`, `0o111` or `0o444`, and a subdirectory of a mode-`0o000` directory. Create the files before changing the mode, and restore modes in a `finally` so `TemporaryDirectory` can clean up when an assertion fails. Property: the call does not raise, and `shutil.which` finds no agent name on the filtered `PATH`; other names resolve as before, except names whose only copy is in an unreadable directory, which may now be missing. As root the modes do not block access and the property must still hold. Run on Python 3.12 or 3.13 (the repo's `.venv`), where the old code raises `PermissionError`.

Regression tests: `tests/test_fixtures.py::test_repo_fixture_hides_host_agents` (readable directory; passes before and after).

Out of scope: other uses of `pathlib` in the tests.

## Acceptance Criteria

- [x] The extended `tests/test_fixtures.py::test_path_without_executables` fails with `PermissionError` before the change and passes after.
- [x] `make check` and `make test` pass.

## Plan

Add a subprocess regression for an unlistable sole PATH directory, then replace an entirely dropped PATH with an empty shadow directory. Run formatting, checks and tests.

## Notes

### 2026-12-09T22:52:53Z lively-ochre-dormouse

The extended property failed on Python 3.13.12 before the fix with PermissionError for modes 0111 and 0000.

### 2026-12-09T23:03:19Z sunny-pearl-puffin

Review failed (work): Dropping the only PATH entry creates an empty PATH, which allows subprocess execution from the current directory instead of hiding agents.
1: pass - On Python 3.13, applying the test diff to merge base and running `TEST_TIER=check .../python -m pytest -q tests/test_fixtures.py::test_path_without_executables` failed with PermissionError for modes 0111 and 0000; `make test` passes on the branch.
2: pass - `make check` passed; `make test` passed (1858 tests, 759 subtests).
defect: fail - With a sole mode-0111 PATH directory and an executable `pi` in the current directory, `path_without_executables` returns `''` and `subprocess.check_output(['pi'], env={'PATH': path})` ran it and printed `escaped`. Preserve an actually empty search path without introducing a current-directory entry, and add a test exercising subprocess execution rather than only `shutil.which`, which returns None for an empty PATH.

### 2026-12-09T23:06:47Z brisk-silver-stoat

Decided: all PATH entries dropped -> use an empty directory under the shadow root, because an empty PATH searches the current directory during subprocess execution.

### 2026-12-09T23:09:26Z brisk-silver-stoat

The subprocess regression failed before the fix: an executable pi in the current directory ran with the empty filtered PATH. It passes with an empty shadow directory.

### 2026-12-09T23:17:03Z honest-silver-crane

Reviewed: The previously reported empty PATH subprocess escape is covered and fixed.
1: pass - Applied the test diff to the merge base and ran `TEST_TIER=check .../.venv/bin/python -m pytest -q tests/test_fixtures.py::test_path_without_executables`; it failed with PermissionError for modes 0111 and 0000 on Python 3.13.12. The branch test passes in `make test`.
2: pass - `make check` passed; `make test` passed (1859 tests, 759 subtests), including the readable-directory regression and subprocess test.

## Summary

Unlistable PATH entries are dropped; if all entries are dropped, an empty shadow directory prevents subprocesses searching the current directory. Permission property and subprocess regression pass; make check and make test pass.

## History

- 2026-12-07T21:40:14Z kind-ochre-toad → backlog
- 2026-12-07T21:40:14Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-HXSYYD
- 2026-12-07T22:21:12Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:06:24Z plan-loop: changed owner
- 2026-12-07T23:06:24Z plan-loop to-plan → planning
- 2026-12-07T23:07:46Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-07T23:07:56Z plan-loop planning → cold-read
- 2026-12-07T23:09:04Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:09:04Z plan-loop cold-read → planning
- 2026-12-07T23:09:08Z plan-loop planning → cold-read
- 2026-12-07T23:09:44Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:09:44Z plan-loop cold-read → planning
- 2026-12-07T23:09:56Z plan-loop planning → to-approve
- 2026-12-09T22:43:20Z human: changed owner
- 2026-12-09T22:43:20Z human to-approve → todo
- 2026-12-09T22:50:14Z lively-ochre-dormouse todo → doing
- 2026-12-09T22:52:16Z lively-ochre-dormouse: ran work with agent_command
- 2026-12-09T22:52:29Z lively-ochre-dormouse: wrote the plan
- 2026-12-09T22:52:53Z lively-ochre-dormouse: changed notes
- 2026-12-09T22:55:22Z lively-ochre-dormouse: changed summary
- 2026-12-09T22:57:23Z lively-ochre-dormouse: changed owner
- 2026-12-09T22:57:23Z lively-ochre-dormouse doing → review
- 2026-12-09T23:00:39Z sunny-pearl-puffin: ran review with agent_command
- 2026-12-09T23:03:19Z sunny-pearl-puffin: changed notes
- 2026-12-09T23:03:19Z sunny-pearl-puffin review → doing
- 2026-12-09T23:06:27Z brisk-silver-stoat: ran work with agent_command
- 2026-12-09T23:06:47Z brisk-silver-stoat: changed notes; wrote the plan
- 2026-12-09T23:09:26Z brisk-silver-stoat: changed notes, summary
- 2026-12-09T23:11:22Z brisk-silver-stoat: changed owner
- 2026-12-09T23:11:22Z brisk-silver-stoat doing → review
- 2026-12-09T23:14:25Z honest-silver-crane: ran review with agent_command
- 2026-12-09T23:17:03Z honest-silver-crane: changed notes; ticked acceptance criteria
- 2026-12-09T23:17:03Z honest-silver-crane review → done
