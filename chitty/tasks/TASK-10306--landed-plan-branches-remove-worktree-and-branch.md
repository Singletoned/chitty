---
title: "Landed plan branches: remove worktree and branch"
status: todo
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

- [ ] New test `tests/test_run_removes_merged_branches.py::test_removes_old_merged_plan_branch`: a `plan/` branch contained in `main`, with a clean worktree and a newest reflog entry over 24 hours old, is removed with its worktree by `chitty run`, which prints `removed merged branch plan/<name>`.
- [ ] Regression tests in `tests/test_run_removes_merged_branches.py`, which keep the branch and worktree: `test_keeps_new_plan_branch` (created now, no commits of its own), `test_keeps_unmerged_plan_branch` (a commit not in `main`, reflog over 24 hours old), and `test_keeps_dirty_plan_worktree` (merged, reflog over 24 hours old, uncommitted change).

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
