---
title: Plain `assert` in the six files `unittest2pytest` cannot parse
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10191
  - TASK-10200
  - TASK-10199
created: 2026-12-02
moved_from: TASK-DNNV6Y
---

## Description

Part of the move to pytest style (`epic:pytest-style`). `TASK-10191`, `TASK-10200` and `TASK-10199` replaced `unittest` assertions with plain `assert`, `pytest.raises` and `pytest.fail` in every test file except six that `unittest2pytest` cannot parse: `tests/test_git.py`, `tests/test_next.py`, `tests/test_property_inbox.py`, `tests/test_renumber_provisional.py`, `tests/test_run_loop.py` and `tests/test_upgrade.py`. Convert those six the same way, by hand or with a script of your own. Leave assertions inside string literals (test source a test writes to disk) alone; the criterion skips lines that start with a quote.

Then add `PT009` and `PT027` (ruff's checks for `unittest` assertions) to `extend-select` in `pyproject.toml`, so `make check` refuses most new ones. They do not catch `self.fail`, `assertLogs` or `assertWarns`; that is acceptable, since the class conversion removes `self` from tests altogether.

Before editing, record `uv run pytest --collect-only -q tests | tail -1`; every test must still be collected and pass afterwards.

## Acceptance Criteria

- [x] `rg -n '^\s*([^\s"\x27].*)?self\.(assert[A-Z]|fail\()' tests; test $? -eq 1` succeeds (no unittest assertions are left), and `pyproject.toml` selects `PT009` and `PT027`.
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Record the collection baseline (1593 tests), convert the six files using automated Ruff fixes where possible and manual edits for the remainder, enable PT009 and PT027, then format, verify collection and run make check.

## Notes

### 2026-12-02T16:27:41Z intrepid-umber-marten

Reviewed: Assertion conversions preserve the tests and the lint rules are enabled.
1: pass - specified rg command returned no matches; pyproject.toml selects PT009 and PT027.
2: pass - make check passed (1593 tests, 873 subtests); collection reports 1593, matching the recorded baseline.

## Summary

Converted the six remaining test files to plain assertions and pytest raises, and enabled Ruff PT009 and PT027. Collection remained at 1593 tests; make check passed (1593 tests and 873 subtests).

## History

- 2026-12-02T11:53:39Z plan-loop → planning
- 2026-12-02T11:56:37Z plan-loop planning → cold-read
- 2026-12-02T12:01:37Z plan-loop cold-read → planning
- 2026-12-02T12:01:40Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-DNNV6Y
- 2026-12-02T13:52:31Z human: changed owner
- 2026-12-02T13:52:31Z human to-approve → todo
- 2026-12-02T14:21:52Z plan-loop: changed dependencies, description
- 2026-12-02T14:23:41Z plan-loop: changed description, acceptance criteria
- 2026-12-02T16:13:39Z brisk-hazel-adder todo → doing
- 2026-12-02T16:16:18Z brisk-hazel-adder: wrote the plan
- 2026-12-02T16:19:20Z brisk-hazel-adder: changed summary
- 2026-12-02T16:21:29Z brisk-hazel-adder doing → review
- 2026-12-02T16:27:41Z intrepid-umber-marten: changed notes; ticked acceptance criteria
- 2026-12-02T16:27:41Z intrepid-umber-marten review → done
