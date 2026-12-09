---
title: 'Test PATH shadowing: survive unreadable PATH entries'
status: todo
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

- [ ] The extended `tests/test_fixtures.py::test_path_without_executables` fails with `PermissionError` before the change and passes after.
- [ ] `make check` and `make test` pass.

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
