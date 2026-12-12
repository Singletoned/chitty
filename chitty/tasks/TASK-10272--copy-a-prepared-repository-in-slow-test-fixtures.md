---
title: Copy a prepared repository in slow test fixtures
status: dropped
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10168
created: 2026-12-03
moved_from: TASK-MXKXJ5
---

## Description

Decided with the person, 2026-12-01: tests could share a Git repository built once, or copy a prepared template. Measured 2026-12-03 in the 11 slowest test files: fixture setup took 55 s of 562 s run one after another, and 33 s of 408 s with `TASK-10168` tried. Building the `review_repo` template costs about 0.65 s per test, 44 tests. So this saves little; weigh it again once `TASK-10168` lands. Linked worktrees hold absolute paths, so a copied template must add its worktrees after copying.

## Summary

Backlog triage 2026-12-11, agreed with the person: measured saving was about 8% (33 s of 408 s) and `TASK-10168` has landed.

## History

- 2026-12-03T12:35:16Z plan-loop → backlog
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-MXKXJ5
- 2026-12-12T00:09:10Z witty-amber-marten: changed summary
- 2026-12-12T00:09:10Z witty-amber-marten backlog → dropped
