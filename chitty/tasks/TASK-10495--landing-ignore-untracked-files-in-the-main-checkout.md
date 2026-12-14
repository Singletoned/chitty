---
title: 'Landing: ignore untracked files in the main checkout'
status: todo
priority: medium
created: 2026-12-12
moved_from: TASK-EQHDZW
---

## Description

`chitty land` and the runner refuse to fast-forward `main` when the main checkout has untracked files, even ones the landing never touches. In tiro on 2026-12-12 the person's own files (`projects.md`, `projects-handover.docx` and an Office lock file `~$ojects.docx`) stopped a `hotfix/` landing, and the agent had to run `git merge --ff-only` by hand.

The refusal is `git.require_clean` in `src/chitty/git.py` (`git status --porcelain`, which lists untracked files). Landing calls it at `src/chitty/land.py` (plan and ticket-only branches, just before `git.fast_forward`) and three times in `_land_code_locked` in `src/chitty/run.py` (task and `hotfix/` branches). A fast-forward only conflicts with an untracked file when an incoming commit adds the same path, and `git merge --ff-only` (`git.fast_forward`) already refuses loudly then, leaving `main` and the file alone.

Change: add a check in `src/chitty/git.py` that raises the same `DirtyWorkingTree` error, but only for modified or staged tracked files (for example `git status --porcelain --untracked-files=no`). Use it at those four landing calls. Keep `require_clean` as it is for its other callers. The runner's message "the main checkout is dirty; a later run retries it" (`_report_dirty_main`) then covers tracked changes only.

When an incoming commit would overwrite an untracked file, let Git refuse and show its error, as any other failed landing does; no special handling is needed for this rare clash.

Out of scope: `chitty init` and `chitty import`, which keep refusing untracked files; ticket worktrees, which keep refusing untracked files.

No property test: each case drives real Git repositories with no pure core, and the cases are a small fixed set.

## Acceptance Criteria

- [ ] New tests in `tests/test_land.py`: with an untracked, not ignored file in the main checkout that the branch does not touch, `chitty land` on a `hotfix/` branch and on a `plan/` branch both advance `main`, and the file keeps its content.
- [ ] New test in `tests/test_landing.py`: when the branch adds a path that exists untracked in the main checkout, `LandingRepo.land()` raises Git's error (`would be overwritten`, naming the path), not `DirtyWorkingTree`; `main` does not move, and the untracked file keeps its content.
- [ ] `tests/test_landing.py::test_dirty_main_checkout_refuses_without_changing_history`, `tests/test_landing.py::test_pending_landing_skips_dirty_main_then_lands` and the `main-dirty` case of `tests/test_land.py::test_task_land_guards` make main dirty with a modified tracked file instead of an untracked one; `test_dirty_main_checkout_refuses_without_changing_history` gets a second, separate case with only a staged new file. All refuse and pass.

## History

- 2026-12-12T21:48:25Z golden-jade-jay → backlog
- 2026-12-12T21:48:25Z golden-jade-jay: changed notes
- 2026-12-12T21:50:31Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:31Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-EQHDZW
- 2026-12-12T23:02:38Z plan-loop: changed owner
- 2026-12-12T23:02:38Z plan-loop to-plan → planning
- 2026-12-12T23:03:25Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T23:03:30Z plan-loop planning → cold-read
- 2026-12-12T23:03:58Z plan-loop: cold read
- 2026-12-12T23:03:59Z plan-loop cold-read → planning
- 2026-12-12T23:04:08Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:04:09Z plan-loop planning → cold-read
- 2026-12-12T23:04:28Z plan-loop: cold read
- 2026-12-12T23:04:29Z plan-loop cold-read → planning
- 2026-12-12T23:04:37Z plan-loop: changed acceptance criteria
- 2026-12-12T23:04:38Z plan-loop planning → cold-read
- 2026-12-12T23:04:59Z plan-loop: cold read
- 2026-12-12T23:05:00Z plan-loop cold-read → planning
- 2026-12-12T23:05:07Z plan-loop: changed acceptance criteria
- 2026-12-12T23:05:08Z plan-loop planning → cold-read
- 2026-12-12T23:05:29Z plan-loop: cold read
- 2026-12-12T23:05:30Z plan-loop cold-read → planning
- 2026-12-12T23:05:33Z plan-loop planning → to-approve
- 2026-12-14T11:59:00Z human to-approve → todo
- 2026-12-14T18:24:09Z zesty-ochre-toad: changed owner
