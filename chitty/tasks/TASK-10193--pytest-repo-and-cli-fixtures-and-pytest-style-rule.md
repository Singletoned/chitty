---
title: Pytest `repo` and `cli` fixtures, and pytest style rule
status: done
labels:
  - epic:pytest-style
priority: first
created: 2026-12-02
moved_from: TASK-QMHB28
---

## Description

Decided with the person, 2026-12-02: tests become pytest functions using pytest fixtures, not `unittest.TestCase` classes. Fixtures share setup without inheritance, so a reused fixture never reruns another class's tests (`TASK-498`), and they can later be widened to module or session scope to share slow Git setup (`TASK-10168`). This ticket adds the two fixtures that replace the base classes, and the rule. Later tickets in `epic:pytest-style` convert the existing tests.

Add to a new `tests/conftest.py`:

- `repo`: does what `RepoTestCase.setUp` in `tests/support.py` does, using pytest's `tmp_path` (resolved) as `tmp` and `monkeypatch` for the environment: a repository directory `tmp / "repo"` holding `chitty.toml` written from `CONFIG`, and an isolated environment. It returns a `RepoDirs` dataclass with `tmp`, `root` and `config_home` paths (the only base-class attributes tests use).
- `cli`: builds on `repo` and does what `CliTestCase.setUp` in `tests/test_cli.py` does, with `monkeypatch`: makes `chitty.cli._terminal_columns` return 100, sets `CHITTY_ACTOR=test-agent` and changes into `root`. It returns a `CliRepo` dataclass with the same three paths plus two methods. `run(*args, exit_code=0)` invokes `cli` through `CliRunner`, asserts `result.exit_code == exit_code` with `result.output` as the message, and returns the click `Result`. `json(*args)` returns `json.loads(run(*args, "--json").stdout)`. These match `CliTestCase.run_cli` and `CliTestCase.json`.

Move the environment that `RepoTestCase.setUp` builds into a pure function `isolated_environ(environ, tmp)` in `tests/support.py`, and use it from both `RepoTestCase` and `repo`, so the two cannot drift. It takes the current environment mapping and the temporary directory and returns the new mapping: the excluded agent variables removed; `HOME`, `XDG_CONFIG_HOME` and `XDG_DATA_HOME` under `tmp`; `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0` and `GIT_CONFIG_VALUE_0` overwritten to set `init.defaultBranch=main`, as today; and every other variable kept. `repo` applies it with `monkeypatch`, as `mock.patch.dict(..., clear=True)` does now: `monkeypatch.delenv` every variable missing from the result and `monkeypatch.setenv` the rest.

Hypothesis refuses `@given` tests that take a function-scoped fixture, because the fixture is not reset between examples. Converted property tests keep today's behaviour (`setUp` also runs once per test, not per example), so add `suppress_health_check=[HealthCheck.function_scoped_fixture]` to both profiles in `tests/__init__.py`, with a comment saying that examples in one test share the fixture's repository.

Put the tests in a new file, `tests/test_fixtures.py`.

Update the convention in `AGENTS.md` (the "Tests are `unittest.TestCase` classes" bullet, which also requires `RepoTestCase` for the inbox), `docs/plan/stack.md` (the "Dev:" line) and `README.md` (the `make check` comment in "Develop"): tests are pytest functions with fixtures, and tests that use the inbox take the `repo` or `cli` fixture.

Out of scope: converting existing tests, and removing `RepoTestCase` and `CliTestCase` (the last ticket in the epic does that).

## Acceptance Criteria

- [x] `uv run pytest -q tests/test_fixtures.py::test_isolated_environ` passes: a Hypothesis property test that, for environments mixing excluded agent variables, `HOME`, `XDG_*`, `GIT_CONFIG_*` and other variables, `isolated_environ` drops every excluded variable, points `HOME`, `XDG_CONFIG_HOME` and `XDG_DATA_HOME` inside `tmp`, sets the three Git settings to `init.defaultBranch=main`, and keeps every other variable unchanged.
- [x] `uv run pytest -q tests/test_fixtures.py::test_cli_fixture` passes: using `cli`, the working directory is `cli.root`, `os.environ["XDG_DATA_HOME"]` is inside `cli.tmp`, and the output of `cli.run("show", <id>)` contains `Fixture ticket`, where `<id>` is `cli.json("add", "Fixture ticket", "-d", "Description.")["id"]`.

## Plan

Extract the shared isolated environment, add repo and cli fixtures with focused property and CLI tests, configure Hypothesis fixture health checks, and update testing conventions. Run formatting and checks before committing and requesting review.

## Notes

### 2026-12-02T14:09:35Z able-umber-otter

Reviewed: Complete diff inspected; `make check` passed (1582 tests).
1: pass - `uv run pytest -q tests/test_fixtures.py::test_isolated_environ` passed. On the merge base with the new tests and fixture wiring, collection failed because `isolated_environ` did not exist; additionally changing its Git value to `wrong` caused the test to fail with `wrong != main`.
2: pass - `uv run pytest -q tests/test_fixtures.py::test_cli_fixture` passed. On the merge base with the new tests and fixture wiring, collection failed because `isolated_environ` did not exist; additionally removing the fixture's `chdir` caused the test to fail on the working-directory assertion.

## Summary

Added shared isolated environment setup, pytest repo and CLI fixtures, Hypothesis profile configuration and testing conventions. Focused fixture tests and make check pass.

## History

- 2026-12-02T11:50:05Z plan-loop → planning
- 2026-12-02T11:52:02Z plan-loop planning → cold-read
- 2026-12-02T11:54:01Z plan-loop: changed description, acceptance criteria
- 2026-12-02T11:54:01Z plan-loop cold-read → planning
- 2026-12-02T11:56:50Z plan-loop planning → cold-read
- 2026-12-02T11:59:25Z plan-loop: changed description
- 2026-12-02T11:59:25Z plan-loop cold-read → planning
- 2026-12-02T11:59:29Z plan-loop planning → cold-read
- 2026-12-02T12:02:06Z plan-loop cold-read → planning
- 2026-12-02T12:02:10Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-QMHB28
- 2026-12-02T13:53:23Z human: changed owner
- 2026-12-02T13:53:23Z human to-approve → todo
- 2026-12-02T13:55:02Z rosy-white-lapwing todo → doing
- 2026-12-02T13:57:29Z rosy-white-lapwing: wrote the plan
- 2026-12-02T14:01:02Z rosy-white-lapwing: changed summary; ticked acceptance criteria
- 2026-12-02T14:03:14Z rosy-white-lapwing doing → review
- 2026-12-02T14:09:35Z able-umber-otter: changed notes
- 2026-12-02T14:09:35Z able-umber-otter review → done
