---
title: '`chitty land`: remove the landed plan worktree'
status: done
created: 2026-12-07
moved_from: TASK-EKWW7B
---

## Description

After `chitty land` lands a `plan/` branch, its worktree and branch stay behind at the landed commit (taidy 2026-12-04; here twice on 2026-12-07). `_remove_merged_branches` in `src/chitty/run.py` removes merged `plan/` branches only at `chitty run` startup and only after `PLAN_BRANCH_RETENTION` (24 hours), so repositories without a runner keep them until someone removes them by hand. Landing a `hotfix/` branch already removes both at once: `_land_code_locked` calls `git.remove_worktree` and `git.delete_branch`, and on failure prints `kept <worktree and branch> after landing <label>: <error>` to stderr instead of failing.

In `land_branch` in `src/chitty/run.py`, after `land(repo)` succeeds for a `plan/` branch, remove its worktree and delete its branch the same way, holding `locks.landing_lock` as the hotfix path does. Move the remove-or-keep block from `_land_code_locked` into one helper taking the main checkout root, worktree, branch and label, and call it from both. Do this even when `land` runs inside that worktree, as hotfix landing already does.

Skip branches starting `plan/loop-`: the plan loop resumes sessions in those worktrees (`src/chitty/planning.py`). `task-` branches that land through `land` are not touched: the runner owns them. `_remove_merged_branches` and its 24-hour retention are unchanged; they still clean up plan branches landed some other way.

Out of scope: `chitty worktree plan` reusing a leftover worktree; existing leftovers.

## Acceptance Criteria

- [ ] New test `tests/test_land.py::test_land_plan_branch_removes_worktree`: rename the `landing` fixture's worktree branch to `plan/example`, commit a ticket edit there, run `chitty land` from inside the worktree; `main` has the edit, the worktree directory is gone and `git branch --list plan/example` is empty. With the branch named `plan/loop-task-1` instead, the worktree and branch stay. Fails today because both stay. No property: one fixed sequence of Git operations.
- [ ] Regression tests: `tests/test_land.py::test_land_hotfix_branch` and `tests/test_land.py::test_land_tickets`.
- [ ] New test `tests/test_land.py::test_land_plan_branch_removes_worktree` (the only test of the new behaviour): rename the `landing` fixture's worktree branch to `plan/example`, commit a ticket edit there, run `chitty land` from inside the worktree; `main` has the edit, the worktree directory is gone and `git branch --list plan/example` is empty. With the branch named `plan/loop-task-1` instead, the worktree and branch stay. Fails today because both stay. No property: one fixed sequence of Git operations.
- [ ] Regression tests: `tests/test_land.py::test_land_hotfix_branch`, `tests/test_land.py::test_land_edit` (now also removes its worktree) and `tests/test_land.py::test_land_tickets`.

## Plan

Add a fixed CLI regression test for ordinary and loop plan branches, verify it fails before the fix, then share the existing cleanup helper and serialize plan landing and cleanup under the landing lock. Run formatting, checks and specified regression tests.

## Notes

### 2026-12-07T21:40:13Z kind-ochre-toad

Suggestion origin: taidy

### 2026-12-08T00:23:15Z honest-teal-lapwing

Decided: duplicated acceptance criteria -> implement the single named test and all three listed regression tests, because the repeated criteria describe the same behavior.

### 2026-12-08T00:24:04Z honest-teal-lapwing

Before the fix, pytest tests/test_land.py::test_land_plan_branch_removes_worktree failed because plan/example retained its worktree; the loop subtest passed. After the fix all tests in tests/test_land.py pass.

### 2026-12-08T00:39:37Z intrepid-maroon-falcon

Reviewed: Plan landing cleanup and loop retention verified; make check passed.
1: pass - test_land_plan_branch_removes_worktree passes; on merge base with the test applied, pytest failed because plan/example worktree still existed, while the loop subtest passed.
2: pass - pytest test_land_hotfix_branch and test_land_tickets passed.
3: pass - same test and baseline failure as criterion 1; both branch cases pass with the change.
4: pass - pytest test_land_hotfix_branch, test_land_edit and test_land_tickets passed.

## Summary

Plan landing now removes ordinary plan worktrees and branches under the landing lock, sharing cleanup with code landing; resumable plan loops are retained. The new test failed before the fix and passes afterward. make check and make test pass.

## History

- 2026-12-07T21:40:13Z kind-ochre-toad → backlog
- 2026-12-07T21:40:13Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-EKWW7B
- 2026-12-07T22:29:18Z kind-ochre-toad backlog → planning
- 2026-12-07T22:29:22Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:29:25Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:30:35Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:30:39Z kind-ochre-toad: changed description, acceptance criteria
- 2026-12-07T22:30:42Z kind-ochre-toad planning → todo
- 2026-12-08T00:19:27Z honest-teal-lapwing todo → doing
- 2026-12-08T00:23:15Z honest-teal-lapwing: changed notes; wrote the plan
- 2026-12-08T00:24:04Z honest-teal-lapwing: changed notes
- 2026-12-08T00:27:37Z honest-teal-lapwing: changed summary
- 2026-12-08T00:33:25Z honest-teal-lapwing: changed owner
- 2026-12-08T00:33:25Z honest-teal-lapwing doing → review
- 2026-12-08T00:39:37Z intrepid-maroon-falcon: changed notes
- 2026-12-08T00:39:37Z intrepid-maroon-falcon review → done
