---
title: Hide host agents like `pi` from the test fixtures' PATH
status: todo
labels:
  - epic:TASK-10152
created: 2026-11-27
---

## Description

Tests that use the `repo` or `cli` fixture still see the host `PATH`. On a Mac with `pi`, `claude` or `codex` installed, a test that runs `chitty run` without installing a fake agent passes; in the Linux check, which has no agents, it fails. This stopped `make release` at 0.9.0 (fixed for one test in d151c974e). Such a test should fail on every machine.

Change the `PATH` that `make_repo` in `tests/conftest.py` sets (via `isolated_environ` in `tests/support.py`) so it cannot find `pi`, `claude` or `codex`, while every other executable still resolves to the same file. Agent executables share directories with tools tests need (`/opt/homebrew/bin` holds both `codex` and `git`), so dropping whole directories will not work.

Design: add `path_without_executables(path, names, shadow_root)` to `tests/support.py`. It replaces each `PATH` entry that is a directory holding one of `names` with a directory under `shadow_root` of symlinks to its other entries. Other entries, including empty entries and paths that are not directories, pass through unchanged, in order. Keep the agent names in a module-level constant. Build the shadow directories once per test session (for example under a session-scoped `tmp_path_factory` directory, cached by source directory): a shadow of `/opt/homebrew/bin` (900 entries) takes about 60 ms, too slow per test.

Tests that put their own fake agent first on `PATH` (for example `install_fake_pi` in `tests/test_next.py`, and the helpers in `tests/conftest.py`) keep working. Fix any test that fails because it relied on a host agent, by giving it a fake one.

Out of scope: tests that use neither the `repo` nor the `cli` fixture; other host tools.

## Acceptance Criteria

- [ ] New property test `tests/test_fixtures.py::test_path_without_executables` (Hypothesis): for generated `PATH`s of temp directories holding generated executable names (some of them agent names), plus empty and nonexistent entries, `shutil.which` finds no agent name on the result, and finds every other name at the same resolved file as on the original `PATH`. Show it fails against a stub that returns `path` unchanged.
- [ ] New test `tests/test_fixtures.py::test_repo_fixture_hides_host_agents`: it first puts a directory holding fake executables `pi` and `tool` on `PATH`, then calls `make_repo`; afterwards `shutil.which("pi")` is `None` and `shutil.which("tool")` resolves to the fake. `tests/test_fixtures.py::test_isolated_environ` is updated to allow the changed `PATH`.
- [ ] Regression tests: `make test` passes on a machine with `pi`, `claude` and `codex` on `PATH`, and `sh scripts/check_linux.sh` passes.

## History

- 2026-11-27T08:49:07Z mellow-amber-wren → backlog
- 2026-11-27T08:49:09Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:04Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:01Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:21Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:40:36Z plan-loop: changed owner
- 2026-12-03T10:40:36Z plan-loop to-plan → planning
- 2026-12-03T10:41:56Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-03T10:41:56Z plan-loop planning → cold-read
- 2026-12-03T10:42:00Z plan-loop: changed title, description
- 2026-12-03T10:43:23Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:43:27Z plan-loop: changed acceptance criteria
- 2026-12-03T10:43:34Z plan-loop cold-read → planning
- 2026-12-03T10:43:38Z plan-loop planning → to-approve
- 2026-12-03T11:41:57Z human: changed owner
- 2026-12-03T11:41:57Z human to-approve → todo
