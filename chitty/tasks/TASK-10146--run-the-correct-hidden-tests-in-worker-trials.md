---
title: Run the correct hidden tests in worker trials
status: done
priority: medium
difficulty: medium
created: 2026-11-29
moved_from: TASK-PJ2EAA
---

## Description

ShellCheck flags the unquoted path list in `scripts/worker_trial/hidden_tests.sh`. A real Git probe reproduced two failures: a landed `tests/test_with space.py` splits into two Git pathspecs; a code-only landed commit exits successfully with `Ran 0 tests`.

Select changed paths under `tests/` that exist in the landed tree. Preserve Git path boundaries through selection, checkout and invocation, including spaces, control whitespace and literal glob characters in paths. Still copy changed fixtures. Test modules are changed files named `test_*.py` under `tests/`. Pass their paths as individual arguments to the trial interpreter’s `python -m unittest`, with the trial code on `PYTHONPATH`. Whether a selected file can be imported remains up to `unittest`; do not add a custom loader. If no modules are runnable because none were selected, report an error before creating the temporary worktree. Deletions do not count as test modules; no need to delete files from the trial. Leave the worker trial runner and output format alone. Use fixed real Git examples for the external command boundary: the cases below exercise distinct path parsing hazards.

## Acceptance Criteria

- [x] In `tests/test_worker_trial_hidden_tests.py::TestHiddenTests::test_landed_test_path_with_space`, a landed test with a space in its filename reads a changed fixture whose name contains a newline and literal brackets, and observes trial code rather than reference code. A tracked file matching the bracket glob exists only in the reference tree and must not be copied. The script reports one passing test and stores its output in `.hidden.out`.
- [x] In `tests/test_worker_trial_hidden_tests.py::TestHiddenTests::test_no_landed_tests_is_an_error`, both a code-only commit and a deletion-only test commit exit nonzero with an explanation before creating a worktree. Neither reports any test run.

## Plan

Use a small Python helper called by the existing shell entry point to preserve NUL-delimited Git paths, select existing changed files and unittest modules before creating a worktree, and invoke Git and unittest with literal individual arguments. Add real Git integration tests for the specified path hazards and empty selections; demonstrate failures before fixing, then run formatting and checks.

## Notes

Before the fix, the focused tests failed: Git split the test filename and quoted the newline fixture, and a code-only commit exited successfully. The deletion case already failed on the old implementation.

Reviewed:
1: pass - make check passes; applying the new test at the merge base and running python -m unittest tests.test_worker_trial_hidden_tests fails with Git pathspec errors for the newline and split space paths.
2: pass - make check passes; the same merge-base run fails for the code-only case (exit 0) and deletion case (worktree created).

## Summary

Preserved NUL-delimited changed paths and literal Git checkout arguments, running selected test files against trial code. Real Git integration tests cover whitespace, glob characters, fixtures and empty selections. Focused tests failed before the fix; make check passes.

## History

- 2026-11-29T09:28:55Z honest-bronze-crane → planning
- 2026-11-29T09:29:04Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:30:03Z honest-bronze-crane: changed description, acceptance criteria
- 2026-11-29T09:30:03Z honest-bronze-crane cold-read → planning
- 2026-11-29T09:30:15Z honest-bronze-crane: changed acceptance criteria
- 2026-11-29T09:30:15Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:31:11Z honest-bronze-crane: changed description, acceptance criteria
- 2026-11-29T09:31:11Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:38:37Z honest-bronze-crane: renumbered from TASK-PJ2EAA
- 2026-11-29T09:45:04Z zesty-russet-zander todo → doing
- 2026-11-29T09:47:27Z zesty-russet-zander: wrote the plan
- 2026-11-29T09:48:07Z zesty-russet-zander: changed notes
- 2026-11-29T09:51:09Z zesty-russet-zander: changed summary; ticked acceptance criteria
- 2026-11-29T10:19:56Z zesty-russet-zander doing → review
- 2026-11-29T10:25:25Z golden-zinc-toad: changed notes
- 2026-11-29T10:25:25Z golden-zinc-toad review → done
