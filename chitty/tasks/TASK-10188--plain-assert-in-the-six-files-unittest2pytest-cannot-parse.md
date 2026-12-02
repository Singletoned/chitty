---
title: Plain `assert` in the six files `unittest2pytest` cannot parse
status: todo
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10191
created: 2026-12-02
moved_from: TASK-DNNV6Y
---

## Description

Part of the move to pytest style (`epic:pytest-style`). `TASK-10191` replaced `unittest` assertions with plain `assert`, `pytest.raises` and `pytest.fail` in every test file except six that `unittest2pytest` cannot parse: `tests/test_git.py`, `tests/test_next.py`, `tests/test_property_inbox.py`, `tests/test_renumber_provisional.py`, `tests/test_run_loop.py` and `tests/test_upgrade.py`. Convert those six the same way, by hand or with a script of your own.

Then add `PT009` and `PT027` (ruff's checks for `unittest` assertions) to `extend-select` in `pyproject.toml`, so `make check` refuses most new ones. They do not catch `self.fail`, `assertLogs` or `assertWarns`; that is acceptable, since the class conversion removes `self` from tests altogether.

Before editing, record `uv run pytest --collect-only -q tests | tail -1`; every test must still be collected and pass afterwards.

## Acceptance Criteria

- [ ] `! rg -n 'self\.(assert[A-Z]|fail\()' tests` succeeds (no matches), and `pyproject.toml` selects `PT009` and `PT027`.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## History

- 2026-12-02T11:53:39Z plan-loop → planning
- 2026-12-02T11:56:37Z plan-loop planning → cold-read
- 2026-12-02T12:01:37Z plan-loop cold-read → planning
- 2026-12-02T12:01:40Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-DNNV6Y
- 2026-12-02T13:52:31Z human: changed owner
- 2026-12-02T13:52:31Z human to-approve → todo
