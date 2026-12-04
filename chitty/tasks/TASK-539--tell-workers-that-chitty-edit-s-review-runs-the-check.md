---
title: Tell workers that `chitty edit -s review` runs the check
status: done
depends_on:
  - TASK-538
created: 2026-11-22
---

## Description

Replaces the second half of `TASK-343`. After `TASK-538`, `chitty edit -s review` runs the configured check itself, so the work guide need not tell workers to run it.

In `src/chitty/roles/work.md`, replace the sentence that tells workers to run `chitty fix`, format and check and then commit (it ends `chitty edit -s review` refuses while the worktree has uncommitted files) with: `` format and commit your changes: `chitty edit -s review` runs the configured check and refuses if it fails or the worktree has uncommitted files. `` The current wording is wrapped over lines near line 23 of `work.md` (`git grep -n "refuses while the worktree" -- src/chitty/roles/work.md`); keep the file wrapped as it is. Update `tests/test_guide_work_commits.py` to assert `runs the configured check and refuses if it fails` in place of its assertions on the old wording.

## Acceptance Criteria

- [ ] `tests/test_guide_work_commits.py` asserts `runs the configured check and refuses if it fails` and no longer asserts `then commit your changes` or `refuses while the worktree has uncommitted files`, reading the guide the way it does today; the old sentence is gone from `src/chitty/roles/work.md`; `make check` passes

## Plan

Update the work guide and its focused assertion, verify the test fails before the guide change, then format and run checks.

## Notes

The updated guide assertion failed against the old guide before the wording change, as expected.

Reviewed: Guide and focused assertion match the requested wording.
1: pass - `make check` reported 1089 tests OK, ruff and pyright passed. Running `.venv/bin/python -m unittest tests.test_guide_work_commits` with the main-branch guide restored temporarily printed FAILED (failures=1), missing the new phrase; the updated guide passes in `make check`. The old assertions and sentence are absent from the diff.

## Summary

Updated the work guide and its assertion. The focused test failed before the wording change; make check passed afterward.

## History

- 2026-11-22T01:11:08Z lively-zinc-newt → todo
- 2026-11-22T01:11:21Z lively-zinc-newt: changed description, acceptance criteria
- 2026-11-22T02:40:38Z quick-umber-eel todo → doing
- 2026-11-22T02:43:01Z quick-umber-eel: wrote the plan
- 2026-11-22T02:43:21Z quick-umber-eel: changed notes
- 2026-11-22T02:44:58Z quick-umber-eel: changed summary
- 2026-11-22T02:46:28Z quick-umber-eel doing → review
- 2026-11-22T02:52:05Z friendly-yellow-adder: changed notes
- 2026-11-22T02:52:05Z friendly-yellow-adder review → done
