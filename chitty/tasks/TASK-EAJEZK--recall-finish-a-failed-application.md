---
title: 'Recall: finish a failed application'
status: dropped
labels:
  - epic:recall
depends_on:
  - TASK-10501
created: 2026-12-12
provisional: true
---

## Description

TASK-10501 has `chitty run` apply a recall (move the ticket to its target status, land the ticket file on `main`, remove the branch and worktree). When that fails part-way, it reports the error and keeps the recall, but nothing finishes the job: the ticket's changed status means normal selection never picks it again.

Change: at the start of each run, before selecting a ticket, `chitty run` applies any pending recall whose ticket no other run holds, taking its run lock. Applying is safe to repeat: whatever step failed, finishing gives the same ticket content and notes as one successful application (no duplicated reason or code-commit notes). A recall whose ticket on `main` is already `done` or at the recall's target status is stale: the startup pass removes it, and leaves any leftover branch or worktree to ordinary branch cleanup. Uncommitted changes in the worktree are never discarded: the run reports them and keeps the recall, so the person can deal with them.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_runner_finishes_failed_recall`: for each failure point before the ticket file reaches `main` (after the branch ticket's status changed, and after the code-commit note), a fresh `chitty run` naming no ticket finishes the recall, and the ticket's content and notes equal those of one successful application.
- [ ] `tests/test_recall.py::test_runner_recall_keeps_uncommitted_work`: with uncommitted changes in the ticket worktree, applying a recall reports them, keeps them and keeps the recall; a startup run leaves alone a recalled ticket another run holds; a stale recall is removed with the ticket and `main` unchanged.

## Summary

Folded into TASK-10501 after the person simplified recalls: the runner retries at the start of each run, so no separate retry ticket is needed.

## History

- 2026-12-12T22:18:41Z plan-loop → planning
- 2026-12-12T22:18:50Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:20:57Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:23:04Z plan-loop: changed summary
- 2026-12-12T22:23:04Z plan-loop planning → dropped
