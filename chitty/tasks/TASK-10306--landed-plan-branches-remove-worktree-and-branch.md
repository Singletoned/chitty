---
title: "Landed plan branches: remove worktree and branch"
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10323
created: 2026-12-03
moved_from: TASK-JWS5BB
---

## Description

Landed `plan/` branches and their worktrees pile up: on 2026-12-04 this repository had 130 local `plan/` branches, 127 already in `main`. `chitty land` (`land.land` in `src/chitty/land.py`) leaves them behind, and `_remove_merged_branches` in `src/chitty/run.py`, which `chitty run` calls at start under the landing lock, only removes ticket branches.

Extend `_remove_merged_branches` to also remove a local `plan/<name>` branch, and its linked worktree, when all of these hold:

- the branch is contained in `main` (`git.is_ancestor`);
- its newest reflog entry is more than 24 hours old (a module-level constant). Use the reflog, not the tip commit date, because a new branch has no commits of its own and already looks merged. Keep a branch with no reflog. Add the reflog lookup to `src/chitty/git.py`;
- its worktree, if any, passes the checks ticket branches already use: not the main checkout, no uncommitted changes, no rebase or merge in progress.

Print the same `removed merged branch <branch>` and `kept merged branch <branch>: <reason>` lines as for ticket branches.

Remove at the start of `chitty run`, not in `chitty land`: `chitty land` runs inside the worktree while the planning session is still using it, and the run start also clears the branches left today. `TASK-10323` makes `scripts/plan_loop.py` recreate a removed worktree when it resumes a session, so this ticket depends on it. A session resumed by hand in a clean, landed worktree could still lose it mid-session; that is accepted, because it fails loudly and resuming again recreates it.

In tests, `GIT_COMMITTER_DATE` does not backdate `git branch`; make the old reflog entry with a commit made under a past `GIT_COMMITTER_DATE`, then fast-forward `main` to it where the branch must count as merged.

Also reword the clean-up note in `AGENTS.md` to drop the merged-branch rule, for example: "Clean up worktrees and branches now and then (decided with the person, 2026-11-22): remove any branch or worktree with no commits for 7 days whose purpose nobody knows, after checking the worktree has no uncommitted changes. Never touch a ticket that is `doing` or `review`."

Out of scope: `hotfix/` branches; removing anything in `chitty land`.

No property test: the inputs are Git repository states with a small fixed set of cases, each listed in the criteria.

## Acceptance Criteria

- [x] New test `tests/test_run_removes_merged_branches.py::test_removes_old_merged_plan_branch`: a `plan/` branch contained in `main`, with a clean worktree and a newest reflog entry over 24 hours old, is removed with its worktree by `chitty run`, which prints `removed merged branch plan/<name>`.
- [x] Regression tests in `tests/test_run_removes_merged_branches.py`, which keep the branch and worktree: `test_keeps_new_plan_branch` (created now, no commits of its own), `test_keeps_unmerged_plan_branch` (a commit not in `main`, reflog over 24 hours old), and `test_keeps_dirty_plan_worktree` (merged, reflog over 24 hours old, uncommitted change).

## Plan

Extend runner cleanup to select old merged plan branches using a Git reflog timestamp helper, reuse existing worktree safety checks, and cover old, new, unmerged, dirty and missing-reflog cases with real Git repositories. Update the cleanup guidance and run checks and tests.

## Notes

### 2026-12-04T21:16:52Z able-quartz-dormouse

Before the fix, the old merged plan removal and dirty-worktree reporting tests both failed as expected; both pass with the change.

### 2026-12-04T21:22:59Z plucky-umber-kestrel

Reviewed: Runner cleanup and complete diff reviewed; make check passes.
1: pass - .venv/bin/python -m pytest tests/test_run_removes_merged_branches.py -q passes; the new removal test fails against the merge base with AssertionError: branch still exists.
2: pass - the focused test run passes all 17 tests, including the new, unmerged and dirty plan worktree regression cases.

## Summary

Runner startup removes merged plan branches older than 24 hours by reflog, preserving missing reflogs and unsafe worktrees. Updated cleanup guidance. Verified make check, the focused cleanup tests and make test (1609 passed).

## History

- 2026-12-03T20:26:15Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-JWS5BB
- 2026-12-04T09:20:36Z plan-loop: changed owner
- 2026-12-04T09:20:36Z plan-loop to-plan → planning
- 2026-12-04T09:22:28Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-04T09:22:28Z plan-loop planning → cold-read
- 2026-12-04T09:23:50Z plan-loop cold-read → planning
- 2026-12-04T09:23:53Z plan-loop: changed description
- 2026-12-04T09:23:53Z plan-loop planning → cold-read
- 2026-12-04T09:25:07Z plan-loop cold-read → planning
- 2026-12-04T09:25:18Z plan-loop planning → to-approve
- 2026-12-04T19:56:44Z human: changed owner
- 2026-12-04T19:56:44Z human to-approve → todo
- 2026-12-04T21:10:59Z able-quartz-dormouse todo → doing
- 2026-12-04T21:13:02Z able-quartz-dormouse: wrote the plan
- 2026-12-04T21:16:52Z able-quartz-dormouse: changed notes, summary
- 2026-12-04T21:18:39Z able-quartz-dormouse: changed owner
- 2026-12-04T21:18:39Z able-quartz-dormouse doing → review
- 2026-12-04T21:22:59Z plucky-umber-kestrel: changed notes; ticked acceptance criteria
- 2026-12-04T21:22:59Z plucky-umber-kestrel review → done
