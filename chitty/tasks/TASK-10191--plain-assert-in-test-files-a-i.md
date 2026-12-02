---
title: Plain `assert` in test files `a`–`i`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10193
created: 2026-12-02
moved_from: TASK-G58D84
---

## Description

Part of the move to pytest style (`epic:pytest-style`). In the test files matching `tests/test_[a-i]*.py`, replace the `unittest` assertion methods (`self.assertEqual`, `self.assertIn`, `self.assertRaisesRegex` and the rest) with a plain `assert` or `pytest.raises`, `self.fail(msg)` with `pytest.fail(msg)`, and `self.assertCountEqual(a, b)` with `assert Counter(a) == Counter(b)`. Tests stay in their classes; later tickets turn the classes into functions. The other letter ranges are separate tickets, so change no file outside this range. `tests/test_git.py` is also out of scope: `TASK-10188` converts it with the other files `unittest2pytest` cannot parse.

Before editing, record `uv run pytest --collect-only -q tests | tail -1`.

Run `uvx unittest2pytest -w -n tests/test_[a-i]*.py` (do not add it as a project dependency), then `make format`, then fix what is left by hand. The tool leaves the file it cannot parse unchanged. Tried on 2026-12-02, it converted all but a handful of calls (it skips `assertCountEqual`). What it got wrong:

- Code that reads `cm.exception` after `with self.assertRaises(...) as cm` must read `cm.value` from the `pytest.raises` result.
- Tests or type errors needed fixing in: `test_cli.py`, `test_command_timeout.py`, `test_config.py`, `test_config_workflow.py`, `test_due_date.py`, `test_example_counts.py` and `test_import_backlog.py`.

Leave assertions inside string literals alone (test source that a test writes to disk, as in `test_mutate.py` and `test_worker_trial_hidden_tests.py`); the criterion skips lines that start with a quote. Keep `self.subTest` and `self.addCleanup`, and helper methods whose names start `assert_` (such as `assert_no_rebase_in_progress`): they are not `unittest` assertions and move with the class conversion.

No property test: this is a mechanical rewrite of tests, and the existing suite still passing with the same number of tests is the check.

## Acceptance Criteria

- [ ] `rg -n '^\s*([^\s"\x27].*)?self\.(assert[A-Z]|fail\()' tests -g 'test_[a-i]*.py' -g '!test_git.py'; test $? -eq 1` succeeds: no unittest assertions are left in the range.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Record the collection baseline, run the requested converter and formatter, repair remaining assertions and conversion errors within scope, then run checks and confirm the collection count before committing.

## Notes

### 2026-12-02T15:31:11Z tidy-silver-stoat

Reviewed: conversion is within scope and preserves the collected suite.
1: pass - specified rg command returned no matches and test exit status 0.
2: pass - make check passed 1593 tests; uv run pytest --collect-only -q tests | tail -1 reported 1593, matching the recorded baseline.

## Summary

Converted assertions in the requested test files, retaining test classes and excluding test_git.py. make check passed (1593 tests); collection remained 1593 before and after.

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
- 2026-12-02T14:21:43Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T14:21:43Z plan-loop planning → cold-read
- 2026-12-02T14:23:30Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:23:50Z plan-loop cold-read → to-approve
- 2026-12-02T15:09:22Z human: changed owner
- 2026-12-02T15:09:22Z human to-approve → todo
- 2026-12-02T15:17:19Z quick-fawn-jay todo → doing
- 2026-12-02T15:19:39Z quick-fawn-jay: wrote the plan
- 2026-12-02T15:22:38Z quick-fawn-jay: changed summary
- 2026-12-02T15:24:53Z quick-fawn-jay doing → review
- 2026-12-02T15:31:11Z tidy-silver-stoat: changed notes
- 2026-12-02T15:31:11Z tidy-silver-stoat review → done
