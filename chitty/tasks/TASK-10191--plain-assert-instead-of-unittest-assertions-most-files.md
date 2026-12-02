---
title: Plain `assert` instead of `unittest` assertions, most files
status: planning
labels:
  - epic:pytest-style
priority: first
owner: plan-loop
depends_on:
  - TASK-10193
created: 2026-12-02
moved_from: TASK-G58D84
---

## Description

Part of the move to pytest style (`epic:pytest-style`). Replace the `unittest` assertion methods in `tests/` (`self.assertEqual`, `self.assertIn`, `self.assertRaisesRegex` and the rest; about 3,900 calls) with a plain `assert` or `pytest.raises`, `self.fail(msg)` with `pytest.fail(msg)`, and `self.assertCountEqual(a, b)` with `assert Counter(a) == Counter(b)`. Tests stay in their classes for now; later tickets turn the classes into functions.

This ticket covers every test file except six: `tests/test_git.py`, `tests/test_next.py`, `tests/test_property_inbox.py`, `tests/test_renumber_provisional.py`, `tests/test_run_loop.py` and `tests/test_upgrade.py`. Tried on 2026-12-02: `uvx unittest2pytest -w -n tests` cannot parse those six (it uses `lib2to3`, which rejects parenthesised `with` statements), so the next ticket converts them.

Running the tool rewrote about 85% of the calls, but the result had 96 failing tests, 165 `ruff check` errors and 108 `pyright` errors. One cause: code that reads `cm.exception` after `with self.assertRaises(...) as cm` must read `.value` from the `pytest.raises` result. Run the tool, then fix what is left by hand. Do not add the tool as a project dependency. Keep `self.subTest` and `self.addCleanup`, and helper methods whose names start `assert_` (such as `assert_no_rebase_in_progress`): they are not `unittest` assertions and move with the class conversion.

Before editing, record `uv run pytest --collect-only -q tests | tail -1` on your branch; every test must still be collected and pass afterwards.

## Acceptance Criteria

- [ ] `! rg -n 'self\.(assert[A-Z]|fail\()' tests -g '!test_git.py' -g '!test_next.py' -g '!test_property_inbox.py' -g '!test_renumber_provisional.py' -g '!test_run_loop.py' -g '!test_upgrade.py'` succeeds (no matches).
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Notes

### 2026-12-02T14:15:31Z witty-russet-badger

This ticket is too large for one independently reviewable session: the scoped search finds 3,452 assertion calls across 176 files, and the description records 96 failing tests plus 273 lint/type errors after the proposed conversion. Collection baseline before editing: 1,582 tests. Split by disjoint groups of test files into small tickets, each converting its group and requiring unchanged collection plus `make check`; retain the six excluded files for their separate ticket. Decide the file groups and dependencies in planning so each can land and be reviewed independently.

## History

- 2026-12-02T11:50:18Z plan-loop → planning
- 2026-12-02T11:51:26Z plan-loop: changed description
- 2026-12-02T11:52:06Z plan-loop planning → cold-read
- 2026-12-02T11:53:37Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T11:53:37Z plan-loop cold-read → planning
- 2026-12-02T11:56:44Z plan-loop planning → cold-read
- 2026-12-02T11:58:23Z plan-loop: changed description
- 2026-12-02T11:58:23Z plan-loop cold-read → planning
- 2026-12-02T11:58:27Z plan-loop planning → cold-read
- 2026-12-02T12:01:52Z plan-loop cold-read → planning
- 2026-12-02T12:01:56Z plan-loop planning → to-approve
- 2026-12-02T12:02:47Z plan-loop: renumbered from TASK-G58D84
- 2026-12-02T13:53:01Z human: changed owner
- 2026-12-02T13:53:01Z human to-approve → todo
- 2026-12-02T14:12:50Z witty-russet-badger todo → doing
- 2026-12-02T14:15:31Z witty-russet-badger: changed owner, notes
- 2026-12-02T14:15:31Z witty-russet-badger doing → to-plan
- 2026-12-02T14:15:42Z plan-loop: changed owner
- 2026-12-02T14:15:42Z plan-loop to-plan → planning
