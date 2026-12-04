---
title: '`chitty worktree`: warn about uncommitted files'
status: done
labels:
  - epic:TASK-10260
created: 2026-12-04
moved_from: TASK-PEM2XN
---

## Description

`chitty worktree` builds every worktree from a commit, so files not yet committed in the main checkout are missing there. In `tiro`, `setup` failed with `No rule to make target 'install'` because the new Makefile was not committed, and nothing said why. Warn instead of leaving people to guess.

In `create_worktree` (`src/chitty/run.py`), straight after `main_repo = Repo.open(...)`, so it comes before any refusal or worktree creation, call `git.uncommitted_paths(main_repo.root)`. If it returns any paths, print one warning to stderr that starts `warning:`, lists every path in backticks, and says they are uncommitted in the main checkout and will not be in the worktree. Then carry on as now. Do not reuse the uncommitted-files warning in `check_setup`: `TASK-10324` removes it. Do this for every kind (`task`, `plan`, `hotfix`). It warns rather than refuses, as `docs/plan/direction.md` (2026-11-23) prefers. Stdout stays only the path, so `cd "$(chitty worktree task 12)"` keeps working.

Mention the warning in the `worktree` section of `docs/plan/cli.md`.

No property: the warning text is fixed and the cases are a small fixed set around Git.

Out of scope: refusing; warning in `chitty run`, whose `refresh_setup` already refuses dirty setup files; the setup guide; the detached kind (`TASK-10290`).

## Acceptance Criteria

- [x] New test `tests/test_worktree_command.py::test_warns_about_uncommitted_main_files`, parametrised over `task`, `plan` and `hotfix`: with an untracked file and a modified tracked file in the main checkout (one the test commits first, not `chitty.toml`), the command exits 0, stdout is only the worktree path, and stderr names both files.
- [x] New test `tests/test_worktree_command.py::test_clean_main_gives_no_warning`: with a clean main checkout, `chitty worktree plan x` prints nothing on stderr.
- [x] Regression tests: the rest of `tests/test_worktree_command.py` passes.

## Plan

Add fixed CLI tests for dirty and clean main checkouts, verify the dirty tests fail first, then warn before worktree creation for task, plan and hotfix and document the warning. Run formatting, checks and worktree tests.

## Notes

### 2026-12-04T22:59:22Z brisk-yellow-wren

Decided: detached worktrees now exist -> leave their warning behavior unchanged, because the ticket explicitly excludes that kind.

### 2026-12-04T22:59:45Z brisk-yellow-wren

Before the fix, the three dirty-main cases failed because stderr was empty; the clean-main case passed.

### 2026-12-04T23:06:48Z brisk-yellow-jay

Reviewed: warning implementation and complete diff checked; make check passes.
1: pass - pytest test_warns_about_uncommitted_main_files passes for all three kinds; at the merge base with branch tests and PYTHONPATH set to its src, all three fail because stderr is empty.
2: pass - pytest test_clean_main_gives_no_warning passes; it also passes at the merge base since clean checkouts already had no warning. Fault injection of an unconditional warning makes it fail with stderr warning: unexpected.
3: pass - pytest -q tests/test_worktree_command.py: 45 passed.

## Summary

Warn on stderr about uncommitted main checkout files before task, plan and hotfix worktree creation; document the warning. The dirty-main tests failed before the fix and all 45 worktree command tests now pass; make check passes.

## History

- 2026-12-04T11:24:18Z plan-loop → planning
- 2026-12-04T11:24:27Z plan-loop planning → cold-read
- 2026-12-04T11:31:06Z plan-loop cold-read → planning
- 2026-12-04T11:31:09Z plan-loop: changed description, acceptance criteria
- 2026-12-04T11:31:12Z plan-loop planning → to-approve
- 2026-12-04T11:31:15Z plan-loop: renumbered from TASK-PEM2XN
- 2026-12-04T19:58:57Z human: changed owner
- 2026-12-04T19:58:57Z human to-approve → todo
- 2026-12-04T22:51:30Z youthful-jade-jay todo → doing
- 2026-12-04T22:53:30Z youthful-jade-jay doing → todo
- 2026-12-04T22:57:07Z brisk-yellow-wren todo → doing
- 2026-12-04T22:59:22Z brisk-yellow-wren: changed notes; wrote the plan
- 2026-12-04T22:59:45Z brisk-yellow-wren: changed notes
- 2026-12-04T23:00:25Z brisk-yellow-wren: changed summary
- 2026-12-04T23:02:19Z brisk-yellow-wren: changed owner
- 2026-12-04T23:02:19Z brisk-yellow-wren doing → review
- 2026-12-04T23:06:48Z brisk-yellow-jay: changed notes; ticked acceptance criteria
- 2026-12-04T23:06:48Z brisk-yellow-jay review → done
