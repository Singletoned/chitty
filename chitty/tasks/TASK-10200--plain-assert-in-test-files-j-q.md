---
title: Plain `assert` in test files `j`–`q`
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10193
created: 2026-12-02
moved_from: TASK-ZCK7AM
---

## Description

Part of the move to pytest style (`epic:pytest-style`). In the test files matching `tests/test_[j-q]*.py`, replace the `unittest` assertion methods (`self.assertEqual`, `self.assertIn`, `self.assertRaisesRegex` and the rest) with a plain `assert` or `pytest.raises`, `self.fail(msg)` with `pytest.fail(msg)`, and `self.assertCountEqual(a, b)` with `assert Counter(a) == Counter(b)`. Tests stay in their classes; later tickets turn the classes into functions. The other letter ranges are separate tickets, so change no file outside this range. `tests/test_next.py` and `tests/test_property_inbox.py` are also out of scope: `TASK-10188` converts them with the other files `unittest2pytest` cannot parse.

Before editing, record `uv run pytest --collect-only -q tests | tail -1`.

Run `uvx unittest2pytest -w -n tests/test_[j-q]*.py` (do not add it as a project dependency), then `make format`, then fix what is left by hand. The tool leaves the files it cannot parse unchanged. Tried on 2026-12-02, it converted all but a handful of calls (it skips `assertCountEqual`). What it got wrong:

- Code that reads `cm.exception` after `with self.assertRaises(...) as cm` must read `cm.value` from the `pytest.raises` result.
- It removed a class around a `@given` test in `test_property_display_path.py` and wrote invalid Python (spaces dropped, as in `deftest_...`). Restore that file with `git checkout --` and change only its assertions, keeping the class and `@given`.
- Tests or type errors needed fixing in: `test_landing_retry.py`, `test_list_performance.py`, `test_no_git_installed.py`, `test_priorities_config.py`, `test_priority_glyphs.py`, `test_property_init_restore.py`, `test_property_provisional.py`, `test_property_ticket_source.py`, `test_provisional_preflight_errors.py` and `test_questions_section.py`.

Leave assertions inside string literals alone (test source that a test writes to disk, as in `test_mutate.py` and `test_worker_trial_hidden_tests.py`); the criterion skips lines that start with a quote. Keep `self.subTest` and `self.addCleanup`, and helper methods whose names start `assert_` (such as `assert_no_rebase_in_progress`): they are not `unittest` assertions and move with the class conversion.

No property test: this is a mechanical rewrite of tests, and the existing suite still passing with the same number of tests is the check.

## Acceptance Criteria

- [x] `rg -n '^\s*([^\s"\x27].*)?self\.(assert[A-Z]|fail\()' tests -g 'test_[j-q]*.py' -g '!test_next.py' -g '!test_property_inbox.py'; test $? -eq 1` succeeds: no unittest assertions are left in the range.
- [x] `make check` passes, and `uv run pytest --collect-only -q tests | tail -1` reports the same number of tests as you recorded before editing.

## Plan

Record the collection baseline, run the requested converter and formatter, restore the problematic property test and excluded files, then fix remaining conversions and type errors. Verify assertion search, collection count and make check before committing and handing off.

## Notes

### 2026-12-02T16:01:48Z eager-khaki-quail

The requested converter reported parse errors for the two expected excluded files; restored the display-path property test before manually converting its assertions.

### 2026-12-02T16:10:22Z sunny-russet-crane

Reviewed: assertion conversions preserve the tests; checked the complete diff.
1: pass - the specified rg assertion search exits successfully with no matches.
2: pass - make check: 1593 passed; uv run pytest --collect-only -q tests: 1593 collected, matching the recorded baseline. In a temporary worktree, injecting an incorrect expected title made pytest -q tests/test_model.py::TestParse::test_parses_sample fail with AssertionError; the worktree was removed.

## Summary

Converted in-scope test assertions to pytest style, retaining classes and excluded files. The assertion search is clean, collection remains 1593 tests, and make check passes (1593 passed).

## History

- 2026-12-02T14:21:45Z plan-loop → cold-read
- 2026-12-02T14:23:34Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:23:54Z plan-loop cold-read → to-approve
- 2026-12-02T14:24:01Z plan-loop: renumbered from TASK-ZCK7AM
- 2026-12-02T15:09:38Z human: changed owner
- 2026-12-02T15:09:38Z human to-approve → todo
- 2026-12-02T15:56:16Z eager-khaki-quail todo → doing
- 2026-12-02T15:58:50Z eager-khaki-quail: wrote the plan
- 2026-12-02T16:01:48Z eager-khaki-quail: changed notes, summary
- 2026-12-02T16:04:05Z eager-khaki-quail doing → review
- 2026-12-02T16:10:22Z sunny-russet-crane: changed notes; ticked acceptance criteria
- 2026-12-02T16:10:22Z sunny-russet-crane review → done
