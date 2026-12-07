---
title: 'Review guide: start by hand with `chitty worktree`'
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10322
  - TASK-10301
created: 2026-12-03
moved_from: TASK-CVXBPJ
---

## Description

`chitty worktree task <ID>` will prepare a `review` ticket (`TASK-10301` and the check ticket), but `src/chitty/roles/review.md` does not mention it, so a reviewer started by hand would still prepare the branch by hand.

In `src/chitty/roles/review.md`, replace:

> Review in the ticket's branch worktree. First run `git status --short`; if there are uncommitted changes, do not inspect or fix them: write a short `--summary` naming the dirty paths, set `-s blocked --owner human`, and stop.

with:

> Review in the ticket's branch worktree; if started by hand, in the one `chitty worktree task <ID>` prints. If it refuses for a conflict, check or forbidden change, fail the review. First run `git status --short`; for uncommitted changes, do not inspect or fix them: write a `--summary` naming the paths, set `-s blocked --owner human`, and stop.

The guide grows by about 20 words, because a hand-started reviewer otherwise never learns of the command.

Edits elsewhere in the file are `TASK-10294`.

## Plan

Update the review worktree bullet in src/chitty/roles/review.md to instruct hand-started reviewers to use chitty worktree task <ID> and fail the review on refusal.

## Notes

### 2026-12-07T09:05:52Z able-bronze-crane

Reviewed: The review guide matches the requested replacement; the complete branch diff contains no other guide changes. `make check` passed; `make test` passed (1783 tests, 757 subtests). No numbered acceptance criteria or required new tests.

## Summary

Updated src/chitty/roles/review.md so hand-started reviewers use chitty worktree task <ID> and fail the review on refusal.

## History

- 2026-12-03T23:36:03Z plan-loop → planning
- 2026-12-03T23:36:12Z plan-loop: changed dependencies
- 2026-12-03T23:39:09Z plan-loop planning → to-approve
- 2026-12-03T23:39:12Z plan-loop: renumbered from TASK-CVXBPJ
- 2026-12-04T09:10:56Z human: changed owner
- 2026-12-04T09:10:56Z human to-approve → todo
- 2026-12-06T21:53:13Z youthful-umber-vole: changed owner
- 2026-12-06T21:53:13Z youthful-umber-vole todo → doing
- 2026-12-06T21:53:56Z youthful-umber-vole: wrote the plan
- 2026-12-06T21:56:57Z youthful-umber-vole: changed owner, summary
- 2026-12-06T21:56:57Z youthful-umber-vole doing → review
- 2026-12-07T08:47:58Z human: changed labels
- 2026-12-07T09:05:52Z able-bronze-crane: changed notes
- 2026-12-07T09:05:52Z able-bronze-crane review → done
