---
title: Plain `assert` in test files `r`–`z`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10193
created: 2026-12-02
moved_from: TASK-AZS8F8
---

## Description

Part of the move to pytest style (`epic:pytest-style`). In the test files matching `tests/test_[r-z]*.py`, replace the `unittest` assertion methods (`self.assertEqual`, `self.assertIn`, `self.assertRaisesRegex` and the rest) with a plain `assert` or `pytest.raises`, `self.fail(msg)` with `pytest.fail(msg)`, and `self.assertCountEqual(a, b)` with `assert Counter(a) == Counter(b)`. Tests stay in their classes; later tickets turn the classes into functions. The other letter ranges are separate tickets, so change no file outside this range. `tests/test_renumber_provisional.py`, `tests/test_run_loop.py` and `tests/test_upgrade.py` are also out of scope: `TASK-10188` converts them with the other files `unittest2pytest` cannot parse.

Before editing, record `uv run pytest --collect-only -q tests | tail -1`.

Run `uvx unittest2pytest -w -n tests/test_[r-z]*.py` (do not add it as a project dependency), then `make format`, then fix what is left by hand. The tool leaves the files it cannot parse unchanged. Tried on 2026-12-02, it converted all but a handful of calls (it skips `assertCountEqual`). What it got wrong:

- Code that reads `cm.exception` after `with self.assertRaises(...) as cm` must read `cm.value` from the `pytest.raises` result.
- It removed the `TestMainCheckFailureMessage` class around a `@given` test in `test_run_log.py` and wrote invalid Python (spaces dropped, as in `deftest_tail_and_paths`). Restore that file with `git checkout --` and change only its assertions, keeping the class and `@given`.
- Tests or type errors needed fixing in: `test_setup_upgrade_dirty.py`, `test_show_authoritative_children.py`, `test_source_copy_errors.py`, `test_store.py`, `test_ticket_ids.py`, `test_ticket_placement_reads.py` and `test_trailer_commits.py`.

Leave assertions inside string literals alone (test source that a test writes to disk, as in `test_mutate.py` and `test_worker_trial_hidden_tests.py`); the criterion skips lines that start with a quote. Keep `self.subTest` and `self.addCleanup`, and helper methods whose names start `assert_` (such as `assert_no_rebase_in_progress`): they are not `unittest` assertions and move with the class conversion.

No property test: this is a mechanical rewrite of tests, and the existing suite still passing with the same number of tests is the check.

## Acceptance Criteria

- [ ] `rg -n '^\s*([^\s"\x27].*)?self\.(assert[A-Z]|fail\()' tests -g 'test_[r-z]*.py' -g '!test_renumber_provisional.py' -g '!test_run_loop.py' -g '!test_upgrade.py'; test $? -eq 1` succeeds: no unittest assertions are left in the range.
- [ ] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Record the collection baseline, run the requested converter, restore excluded files and repair its malformed and incomplete conversions, then format, check collection and the full suite, and commit.

## Notes

### 2026-12-02T15:44:18Z rosy-coral-falcon

Converter required repairs to exception values, the preserved run-log property test, and mutant tests that catch pytest failure exceptions. Collection was 1593 before and after; make check passes.

### 2026-12-02T15:52:52Z able-navy-quail

Reviewed: Mechanical conversion preserves the in-scope tests and their assertions.
1: pass - the specified rg assertion scan returns no matches.
2: pass - make check passes (1593 passed); uv run pytest --collect-only -q tests reports 1593, matching the recorded baseline.

## Summary

Converted in-scope r–z test assertions to pytest style, preserving classes and test source strings. The assertion scan is clear, collection remains 1593, and make check passes.

## History

- 2026-12-02T14:21:46Z plan-loop → cold-read
- 2026-12-02T14:23:38Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:23:58Z plan-loop cold-read → to-approve
- 2026-12-02T14:24:01Z plan-loop: renumbered from TASK-AZS8F8
- 2026-12-02T15:09:31Z human: changed owner
- 2026-12-02T15:09:31Z human to-approve → todo
- 2026-12-02T15:34:54Z rosy-coral-falcon todo → doing
- 2026-12-02T15:37:44Z rosy-coral-falcon: wrote the plan
- 2026-12-02T15:44:18Z rosy-coral-falcon: changed notes, summary
- 2026-12-02T15:46:34Z rosy-coral-falcon doing → review
- 2026-12-02T15:52:52Z able-navy-quail: changed notes
- 2026-12-02T15:52:52Z able-navy-quail review → done
