---
title: Remove `RepoTestCase` and `CliTestCase`; ban `unittest.TestCase`
status: todo
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10190
created: 2026-12-02
moved_from: TASK-YTQQGF
---

## Description

Last step of the move to pytest style (`epic:pytest-style`). Once every test class is converted, delete `RepoTestCase` (`tests/support.py`) and `CliTestCase` (`tests/test_cli.py`). Then make `make check` refuse new `unittest.TestCase` classes: in `pyproject.toml`, add `TID251` to `extend-select` and ban `unittest.TestCase` under `[tool.ruff.lint.flake8-tidy-imports.banned-api]`, with a message that points to the `repo` and `cli` fixtures in `tests/conftest.py`. Tried 2026-12-02: with that setting `ruff check` reports `TID251` on `class X(unittest.TestCase)`. `unittest.mock` stays allowed.

## Acceptance Criteria

- [ ] `rg -n 'TestCase\b' tests` prints nothing.
- [ ] `make check` passes, and adding a file under `tests/` that subclasses `unittest.TestCase` makes `uv run ruff check --no-fix tests` fail with `TID251`.

## History

- 2026-12-02T11:51:54Z plan-loop → planning
- 2026-12-02T11:52:30Z plan-loop planning → cold-read
- 2026-12-02T11:56:22Z plan-loop: changed dependencies
- 2026-12-02T11:56:22Z plan-loop cold-read → planning
- 2026-12-02T11:57:00Z plan-loop planning → cold-read
- 2026-12-02T12:02:27Z plan-loop cold-read → planning
- 2026-12-02T12:02:31Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-YTQQGF
- 2026-12-02T13:54:54Z human: changed owner
- 2026-12-02T13:54:54Z human to-approve → todo
