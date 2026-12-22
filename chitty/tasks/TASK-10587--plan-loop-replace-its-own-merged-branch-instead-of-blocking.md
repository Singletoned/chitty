---
title: 'Plan loop: replace its own merged branch instead of blocking'
status: done
labels:
  - bug
priority: high
depends_on:
  - TASK-10601
created: 2026-12-21
moved_from: TASK-PGNHG5
---

## Description

When `chitty run --mode plan` starts planning a ticket, it makes the branch `plan/loop-<id>` and its worktree. If that branch is left over from an earlier session, `chitty worktree plan` refuses (`branch ... already exists`) and the loop sets the ticket to `blocked`. This happens to any ticket planned again within 24 hours, for example after a `deferred` outcome: `chitty land` keeps `plan/loop-` branches so sessions can resume, and `_remove_merged_branches` in `src/chitty/run.py` keeps them for `PLAN_BRANCH_RETENTION`. It happened to TASK-10513.

In `_run_plan` in `src/chitty/planning.py`, before it calls `chitty worktree plan`, remove the ticket's leftover `plan/loop-<id>` branch and its worktree, if any, when it is safe.

- Safe means that `main_branch` contains the branch, and its worktree, if any, is not the main checkout, has no uncommitted changes and has no rebase or merge in progress. The branch's age and reflog do not matter. Ignored files, such as scratch files in `tmp/`, are deleted with the worktree, as in today's clean-up. Share the checks and removal in `_remove_merged_branches`, including the `git worktree prune` first, and hold the landing lock as it does.
- If the branch is not safe to remove, or Git fails to remove it or its worktree, block the ticket as today. Add the reason or Git's error to the note after the existing `Plan loop could not prepare the worktree:` text, for example `worktree has uncommitted changes`.

TASK-10601 makes `_run_plan` hold the ticket's session lock by this point, so no other session is using the worktree.

Do this in the loop, not in `_remove_merged_branches`, because `chitty run --mode plan` does not call that function.

Add the new behaviour to the clean-up item in `docs/plan/next-action-and-runner.md`.

Out of scope: `chitty worktree plan` run by hand, which still refuses an existing branch; the 24-hour wait at the start of a run; a leftover worktree directory with no branch, which still blocks; tests for a rebase or merge in progress (TASK-10600).

No property test: the inputs are a small fixed set of Git states.

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_run_plan_replaces_merged_branch`: with a newly made `plan/loop-task-1` branch that `main` contains, checked out in a clean `.worktrees/plan-loop-task-1`, and a later commit on `main`, `chitty run --mode plan` runs the planning agent in a worktree on `plan/loop-task-1` that includes the later commit, and the ticket is not `blocked`. The same holds when the leftover branch has no worktree. Fails today because the ticket is blocked.
- [ ] `tests/test_planning.py::test_run_plan_blocks_unpreparable_new_plan`, which today expects a merged branch to block, instead covers three leftover `plan/loop-task-1` branches: one with a commit not in `main`; a merged one whose worktree has an uncommitted file; and a merged one whose clean worktree Git refuses to remove because of `git worktree lock`. In each, the agent does not run, the ticket is `blocked` with a note giving the reason or Git's error, and the branch remains, as does the uncommitted file in the second case. Fails today because the note gives only `already exists`.
- [ ] Regression tests: `tests/test_planning.py::test_run_plan_blocks_unpreparable_ticket` and all of `tests/test_run_removes_merged_branches.py`.

## Plan

Extract shared merged-branch safety and removal into a helper, invoke it under the landing lock before planning, and report failures in the existing blocked note. Add fixed-state regression tests and update the runner cleanup documentation.

## Notes

### 2026-12-21T20:41:43Z quick-zinc-ibis

Suggestion origin: chitty

### 2026-12-22T02:30:59Z youthful-violet-badger

Before the fix, the two merged-branch replacement cases failed (pytest printed FF); the combined five-case run then exceeded 120 seconds before reporting details.

### 2026-12-22T03:03:29Z youthful-violet-badger

Confirmed against unfixed code: dirty-worktree case fails because the blocked note lacks the uncommitted-changes reason. With the fix, both replacement cases and all three unsafe cases pass, as do the requested cleanup regressions.

### 2026-12-22T03:23:34Z friendly-umber-quail

Reviewed: Implementation and complete diff checked; make check passed.
1: pass - pytest test_run_plan_replaces_merged_branch passed both cases; in a detached merge-base checkout with branch tests and its own environment, both failed because the plan record was absent.
2: pass - pytest test_run_plan_blocks_unpreparable_new_plan passed all three cases; on the merge base, unmerged and dirty cases failed on the missing reason, while locked passed because the existing Git error contains locked.
3: pass - pytest test_run_plan_blocks_unpreparable_ticket and tests/test_run_removes_merged_branches.py passed; 23 targeted cases passed in total.

## Summary

The plan loop now replaces its own safely merged branch and clean worktree under the landing lock, reporting unsafe states or Git errors when blocked. Added fixed-state coverage and updated cleanup documentation. Verified 23 targeted and regression cases plus make check; the dirty-worktree test fails against the original code.

## History

- 2026-12-21T20:41:42Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:43Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:32Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:32Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-PGNHG5
- 2026-12-21T21:15:40Z plan-loop to-plan → planning
- 2026-12-21T21:16:43Z plan-loop: changed title, description, acceptance criteria
- 2026-12-21T21:16:44Z plan-loop planning → cold-read
- 2026-12-21T21:17:11Z plan-loop: cold read
- 2026-12-21T21:17:12Z plan-loop cold-read → planning
- 2026-12-21T21:17:23Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:17:25Z plan-loop planning → cold-read
- 2026-12-21T21:17:52Z plan-loop: cold read
- 2026-12-21T21:17:54Z plan-loop cold-read → planning
- 2026-12-21T21:18:38Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-21T21:18:40Z plan-loop planning → cold-read
- 2026-12-21T21:19:13Z plan-loop: cold read
- 2026-12-21T21:19:15Z plan-loop cold-read → planning
- 2026-12-21T21:19:26Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:19:30Z plan-loop planning → cold-read
- 2026-12-21T21:19:58Z plan-loop: cold read
- 2026-12-21T21:19:59Z plan-loop cold-read → planning
- 2026-12-21T21:20:09Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:20:12Z plan-loop planning → cold-read
- 2026-12-21T21:20:40Z plan-loop: cold read
- 2026-12-21T21:20:42Z plan-loop cold-read → planning
- 2026-12-21T21:20:54Z plan-loop: changed description
- 2026-12-21T21:20:56Z plan-loop planning → cold-read
- 2026-12-21T21:21:17Z plan-loop: cold read
- 2026-12-21T21:21:18Z plan-loop cold-read → planning
- 2026-12-21T21:21:33Z plan-loop planning → to-approve
- 2026-12-21T21:48:54Z human to-approve → todo
- 2026-12-22T01:15:11Z youthful-violet-badger todo → doing
- 2026-12-22T01:34:21Z youthful-violet-badger: ran work with agent_command
- 2026-12-22T01:34:50Z youthful-violet-badger: wrote the plan
- 2026-12-22T02:30:59Z youthful-violet-badger: changed notes
- 2026-12-22T03:03:29Z youthful-violet-badger: changed notes
- 2026-12-22T03:04:21Z youthful-violet-badger: changed summary
- 2026-12-22T03:12:31Z youthful-violet-badger: changed owner
- 2026-12-22T03:12:31Z youthful-violet-badger doing → review
- 2026-12-22T03:21:34Z friendly-umber-quail: ran review with agent_command
- 2026-12-22T03:23:34Z friendly-umber-quail: changed notes
- 2026-12-22T03:23:34Z friendly-umber-quail review → done
