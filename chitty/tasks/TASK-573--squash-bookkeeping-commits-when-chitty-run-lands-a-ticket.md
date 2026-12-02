---
title: Squash bookkeeping commits when `chitty run` lands a ticket
status: done
labels:
  - epic:TASK-10154
depends_on:
  - TASK-339
  - TASK-574
created: 2026-11-22
---

## Description

`git.squash_bookkeeping` (`src/chitty/git.py`, from `TASK-574`) collapses a ticket branch's two or more `chitty: ` bookkeeping commits into one `chitty: land <ID>` commit, keeping implementation commits as they are. Nothing calls it yet. Call it when `chitty run` lands a ticket, so `main` gets one bookkeeping commit per ticket instead of dozens.

Change `_land_locked` in `src/chitty/run.py`: in the landing-attempt loop, right after `git.add_task_trailers(worktree, main_branch, branch, action.id)`, call `git.squash_bookkeeping(worktree, main_branch, branch, action.id, ticket_directories)`. Build `ticket_directories` once, before the loop, the way `_agent_sessions` already does: each of `main_repo.contexts()`'s `directory` relative to `main_repo.root`, as a `PurePosixPath`. It runs on every attempt; a later attempt may squash again, which leaves the tree unchanged.

A `ChittyError` from it fails the landing like any other landing error. It leaves the branch as it was (it rolls back any rewrite), so the ticket can land on a later run. An interrupt during the rewrite is out of scope.

Out of scope: `chitty land` for `plan/` branches, reviewers landing by hand, and the quick rebase retries inside the loop (they only rebase the already-squashed branch).

Test: add `tests/test_landing.py::TestLanding::test_landing_squashes_bookkeeping_commits`, using `LandingTestCase`. On the ticket worktree, commit in order: a ticket-file edit (replace `Description.` in its Description) with subject `chitty: edit TASK-1`, a new file `src/work.py` with subject `work`, then the ticket set to `done` with subject `chitty: edit TASK-1`. Call `self.land()`. Then the subjects of the commits from the old `main` tip to `main`, oldest first, are exactly `work` then `chitty: land TASK-1`, and `main`'s tree equals the branch tip's tree from before landing. No property test: this is a real-Git integration check, and `TASK-339` and `TASK-574` already have property tests for the planning and the rewrite.

## Acceptance Criteria

- [x] New test `tests/test_landing.py::TestLanding::test_landing_squashes_bookkeeping_commits` passes, and fails without the new call. Regression tests: `tests/test_landing.py`, `tests/test_landing_retry.py` and `tests/test_review_merge.py` pass
- [x] `make check` passes

## Plan

Add the specified real-Git landing test and confirm it fails before the change. Build ticket directories once and invoke the existing bookkeeping squash after adding trailers on each landing attempt. Run the requested regression tests and make check, then commit and hand off.

## Notes

### 2026-12-02T19:53:14Z lively-ebony-dormouse

The new landing integration test fails before the fix: main retains both chitty: edit TASK-1 commits around work instead of the expected single land commit.

### 2026-12-02T20:04:29Z friendly-hazel-wren

Reviewed:
1: pass - The new landing test and all three regression files pass (57 tests); applying the test to the merge base and running pytest tests/test_landing.py::TestLanding::test_landing_squashes_bookkeeping_commits fails because the two edit commits remain instead of a land commit.
2: pass - make check: 1486 passed, 835 subtests passed; ruff and pyright pass.

## Summary

Runner landing now squashes bookkeeping commits after adding task trailers, preserving the final tree. The new integration test failed before the change and passes afterward; landing regression tests and make check pass.

## History

- 2026-11-22T10:10:57Z friendly-jade-stoat → todo
- 2026-11-22T10:11:46Z friendly-jade-stoat: changed description
- 2026-11-22T10:11:46Z friendly-jade-stoat todo → backlog
- 2026-11-22T10:14:11Z friendly-jade-stoat: changed dependencies
- 2026-11-30T20:29:44Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:40Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:41Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:36:46Z plan-loop: changed owner
- 2026-12-02T14:36:46Z plan-loop to-plan → planning
- 2026-12-02T14:37:35Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:37:35Z plan-loop planning → cold-read
- 2026-12-02T14:37:46Z plan-loop: changed description
- 2026-12-02T14:40:38Z plan-loop: changed description
- 2026-12-02T14:40:38Z plan-loop cold-read → planning
- 2026-12-02T14:40:42Z plan-loop planning → to-approve
- 2026-12-02T14:40:49Z plan-loop: changed description
- 2026-12-02T15:12:16Z human: changed owner
- 2026-12-02T15:12:16Z human to-approve → todo
- 2026-12-02T19:50:34Z lively-ebony-dormouse todo → doing
- 2026-12-02T19:52:51Z lively-ebony-dormouse: wrote the plan
- 2026-12-02T19:53:14Z lively-ebony-dormouse: changed notes
- 2026-12-02T19:56:50Z lively-ebony-dormouse: changed summary
- 2026-12-02T19:58:51Z lively-ebony-dormouse doing → review
- 2026-12-02T20:04:29Z friendly-hazel-wren: changed notes; ticked acceptance criteria
- 2026-12-02T20:04:29Z friendly-hazel-wren review → done
