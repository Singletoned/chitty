---
title: 'Tests: one temporary data home for the whole run'
status: todo
difficulty: low
created: 2026-11-12
---

## Description

Tests can still write to the real inbox registry, `~/.local/share/chitty/inbox/`. `register_project` in `src/chitty/config.py` writes under `chitty_data_path()`, which falls back to `~/.local/share` when `XDG_DATA_HOME` is unset. `chitty init`, `init_repo`, `chitty suggest` with a path and `chitty inbox --pull` all reach it. The `repo` and `cli` fixtures in `tests/conftest.py` point `XDG_DATA_HOME` at a temporary directory, but a test that builds its own repository under `tmp_path` without them gets the real data home. The registry on this machine holds two Python temporary directories (`tmp_du8c1ni`, 2026-11-24; `tmps0tf3zag`, 2026-11-18, inside a ticket worktree) that nobody can trace to a script, so a test is the likely writer.

Fix it once for every test, not test by test. In `tests/conftest.py`, add a session-scoped autouse fixture (beside `shadow_root`) that sets `os.environ["XDG_DATA_HOME"]` to a fresh directory from `tmp_path_factory` before any test runs, and restores the old value at the end of the session (yield inside `pytest.MonkeyPatch.context()`, which handles an unset original). Each `pytest-xdist` worker gets its own, because each has its own session and base temporary directory. Setting it in `os.environ` means `chitty` subprocesses started by tests inherit it. Fixtures and tests that set their own `XDG_DATA_HOME` (`isolated_environ` in `tests/support.py`, `tests/test_retro.py`, `tests/test_upgrade.py`, `tests/test_property_inbox.py` and others) keep doing so; their function-scoped patches restore to the session value.

Out of scope:

- Changing directory or removing `CHITTY_ROOT` before each test: that is `TASK-563`.
- Agents probing by hand in scratchpads, and worker trials (`scripts/worker_trial/run_trial.sh` gives each trial its own project name on purpose).
- Deleting the leftover registrations already on this machine.
- `XDG_CONFIG_HOME` and `HOME`: reading the real global config does not write to the registry.

No property test suits this: it is one fixed fact about the test environment, with no inputs to vary.

## Acceptance Criteria

- [ ] New test `tests/test_data_home_isolation.py::test_data_home_is_temporary`, a pytest function that takes `tmp_path_factory` but not the `repo` or `cli` fixture, asserts that `chitty_data_path().resolve()` (from `src/chitty/config.py`) is inside `tmp_path_factory.getbasetemp().resolve()`. It fails without the new fixture and passes with it.
- [ ] `make check` and `make test` pass.

## History

- 2026-11-12T21:43:35Z kind-yellow-vole → backlog
- 2026-11-12T21:43:37Z kind-yellow-vole: changed notes
- 2026-11-17T17:55:08Z kind-umber-toad: changed notes
- 2026-11-24T22:40:04Z zesty-coral-newt: changed notes
- 2026-11-30T19:13:58Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T20:31:13Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:49Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:02:34Z plan-loop: changed owner
- 2026-12-01T23:02:34Z plan-loop to-plan → planning
- 2026-12-01T23:03:44Z plan-loop: replaced notes; changed difficulty, description, acceptance criteria
- 2026-12-01T23:03:44Z plan-loop planning → cold-read
- 2026-12-01T23:03:50Z plan-loop: changed acceptance criteria
- 2026-12-01T23:04:09Z plan-loop: changed description
- 2026-12-05T10:01:26Z mellow-ginger-raven: changed owner, notes
- 2026-12-05T10:01:26Z mellow-ginger-raven cold-read → to-plan
- 2026-12-05T23:34:34Z plan-loop: changed owner
- 2026-12-05T23:34:34Z plan-loop to-plan → planning
- 2026-12-05T23:35:39Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-05T23:35:39Z plan-loop planning → cold-read
- 2026-12-05T23:36:40Z plan-loop: changed description
- 2026-12-05T23:36:40Z plan-loop cold-read → planning
- 2026-12-05T23:36:43Z plan-loop planning → to-approve
- 2026-12-05T23:58:31Z human: changed owner
- 2026-12-05T23:58:31Z human to-approve → todo
