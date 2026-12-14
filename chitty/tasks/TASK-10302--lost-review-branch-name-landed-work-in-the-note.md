---
title: 'Lost review branch: name landed work in the note'
status: dropped
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-AGY87G
---

## Description

When `chitty run` reviews a ticket whose branch and worktree are gone, `_run_ticket_with_log` in `src/chitty/run.py` sets it to `error` with a `Runner error (review)` note. `src/chitty/roles/repair.md` (second bullet) then tells the repair agent to search reflogs, other worktrees and `git log --all` for commits whose `Task:` trailer is this ID and that change more than the ticket file.

That search can only find landed work. Deleting a branch and its worktree also deletes their reflogs, so unlanded commits are reachable from no ref and `git log --all` cannot see them, whatever their messages say. In the two cases seen (`TASK-318`, `TASK-540`) the work had already landed on the main branch, where trailers do find it.

Change:

- In the missing-branch block of `_run_ticket_with_log`, look for landed work with the existing `check.unfinished_landed(git.trailer_commits(main_root, <configured main branch>), {action.id: "review"}, <ticket directories>)` (move it into `git.py` if importing `check` from `run` makes a cycle). If it finds a commit, add a sentence to the note naming its first 10 characters and saying the work is on the main branch. The status stays `error`; the owner is unchanged and no agent starts, as now.
- Replace the second bullet of `src/chitty/roles/repair.md`: if the ticket branch was missing, do not search for it. If the note names a commit on the main branch, set `blocked` asking a person to check that commit and mark the ticket `done` if it completes the work. Otherwise set `blocked` saying no landed work was found and the ticket branch and worktree are missing.
- Update item 1 under "Before a review" in `docs/plan/next-action-and-runner.md` to match.

Out of scope: recovering unlanded work from unreachable commits (`git fsck`); setting `blocked` directly from the runner instead of `error`.

No property test: one fixed Git state that needs the runner; the commit choice reuses `unfinished_landed`, which `tests/test_unfinished_landed.py` already covers.

## Acceptance Criteria

- [ ] A new test in `tests/test_review_merge.py`, set up like `test_missing_review_branch_errors_and_is_selected_for_repair` plus a commit made directly on `main` with a `Task: TASK-1` trailer that changes a file outside `chitty/`: the run prints `TASK-1: review → error` and the note contains that commit's first 10 characters and the branch name `main`. Fails before the change.
- [ ] `test_missing_review_branch_errors_and_is_selected_for_repair` also asserts the note contains the first 10 characters of no commit on `main` (its `edit 1 -s review` made a Chitty commit with a `Task: TASK-1` trailer there).
- [ ] Regression tests: `tests/test_unfinished_landed.py` passes; `make check` passes.

## Summary

Superseded by `TASK-10479` (Review tickets without an existing branch), landed 2026-12-12: a review ticket with no branch is now reviewed from a fresh branch at `main`, so the missing-branch error and the repair guide search are gone.

## History

- 2026-12-03T20:26:26Z plan-loop → backlog
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-AGY87G
- 2026-12-11T23:37:43Z witty-amber-marten: changed notes
- 2026-12-11T23:37:43Z witty-amber-marten backlog → to-plan
- 2026-12-12T11:13:41Z plan-loop: changed owner
- 2026-12-12T11:13:41Z plan-loop to-plan → planning
- 2026-12-12T11:15:24Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-12T11:15:28Z plan-loop planning → cold-read
- 2026-12-12T11:15:58Z plan-loop: cold read
- 2026-12-12T11:15:59Z plan-loop cold-read → planning
- 2026-12-12T11:16:12Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:16:13Z plan-loop planning → cold-read
- 2026-12-12T11:16:34Z plan-loop: cold read
- 2026-12-12T11:16:35Z plan-loop cold-read → planning
- 2026-12-12T11:16:41Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:16:45Z plan-loop planning → cold-read
- 2026-12-12T11:17:09Z plan-loop: cold read
- 2026-12-12T11:17:10Z plan-loop cold-read → planning
- 2026-12-12T11:17:15Z plan-loop planning → to-approve
- 2026-12-14T18:24:12Z zesty-ochre-toad: changed owner
- 2026-12-14T21:30:11Z plan-loop: changed description
- 2026-12-14T21:39:04Z plan-loop: changed summary
- 2026-12-14T21:39:04Z plan-loop to-approve → dropped
- 2026-12-14T21:39:43Z plan-loop: changed summary
