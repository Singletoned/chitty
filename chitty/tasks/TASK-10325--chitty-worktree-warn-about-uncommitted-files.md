---
title: '`chitty worktree`: warn about uncommitted files'
status: todo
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

- [ ] New test `tests/test_worktree_command.py::test_warns_about_uncommitted_main_files`, parametrised over `task`, `plan` and `hotfix`: with an untracked file and a modified tracked file in the main checkout (one the test commits first, not `chitty.toml`), the command exits 0, stdout is only the worktree path, and stderr names both files.
- [ ] New test `tests/test_worktree_command.py::test_clean_main_gives_no_warning`: with a clean main checkout, `chitty worktree plan x` prints nothing on stderr.
- [ ] Regression tests: the rest of `tests/test_worktree_command.py` passes.

## History

- 2026-12-04T11:24:18Z plan-loop → planning
- 2026-12-04T11:24:27Z plan-loop planning → cold-read
- 2026-12-04T11:31:06Z plan-loop cold-read → planning
- 2026-12-04T11:31:09Z plan-loop: changed description, acceptance criteria
- 2026-12-04T11:31:12Z plan-loop planning → to-approve
- 2026-12-04T11:31:15Z plan-loop: renumbered from TASK-PEM2XN
- 2026-12-04T19:58:57Z human: changed owner
- 2026-12-04T19:58:57Z human to-approve → todo
