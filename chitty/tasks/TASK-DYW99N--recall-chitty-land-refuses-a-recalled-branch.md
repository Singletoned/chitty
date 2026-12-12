---
title: 'Recall: `chitty land` refuses a recalled branch'
status: dropped
labels:
  - epic:recall
depends_on:
  - TASK-10502
created: 2026-12-12
provisional: true
---

## Description

`chitty edit --recall` (TASK-10502) stops a recalled ticket reaching `done`, and the runner lands only `done` tickets. Manual `chitty land` (`src/chitty/land.py`) does not check status, so it could still land a recalled ticket's branch.

Change: `chitty land` on a ticket branch takes the per-ticket write lock from TASK-10502 (in the same order as there) and holds it from a recall check through the fast-forward. While the ticket is recalled it refuses, with the same explanation the status gates give. A recall that waited for a landing finds the branch already on `main` and is refused without writing a mark, with an error saying the ticket has landed and to add a new ticket that replaces its code.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_land_refuses_recalled_branch`: `chitty land` on a recalled ticket's branch fails with the explanation and leaves `main` unchanged.
- [ ] `tests/test_recall.py::test_land_recall_race`: with a ticket still `doing` on its branch, and each operation confirmed to hold the lock before the other starts (bounded wait, so a deadlock fails the test): recall first makes landing fail; land first lands the branch, then the recall fails with the landed explanation and writes no mark.

## Summary

Not needed: `chitty land` of a branch with code already requires `done` (`land_branch`), which a recalled ticket cannot reach (TASK-10502).

## History

- 2026-12-12T22:32:58Z plan-loop → planning
- 2026-12-12T22:33:48Z plan-loop planning → cold-read
- 2026-12-12T22:34:11Z plan-loop: cold read
- 2026-12-12T22:34:12Z plan-loop cold-read → planning
- 2026-12-12T22:34:33Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:34:35Z plan-loop planning → cold-read
- 2026-12-12T22:35:05Z plan-loop: cold read
- 2026-12-12T22:35:06Z plan-loop cold-read → planning
- 2026-12-12T22:35:15Z plan-loop: changed summary
- 2026-12-12T22:35:15Z plan-loop planning → dropped
