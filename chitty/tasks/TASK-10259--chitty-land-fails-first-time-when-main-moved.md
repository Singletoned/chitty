---
title: "`chitty land` fails first time when `main` moved"
status: planning
labels:
  - bug
  - epic:TASK-10154
owner: plan-loop
created: 2026-12-02
---

## Description

Planning TASK-73 on `plan/loop-task-73`: the first `chitty land` printed git's 'Not possible to fast-forward, aborting' hint block and exited; an immediate second `chitty land` with no changes succeeded (it rebased). Expected: `land` rebases onto a moved `main` the first time, or says plainly to rerun. Cost: one confusing failure and a retry.

## Notes

### 2026-12-02T15:48:39Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:38Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:39Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:15Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:54Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:45Z kind-ebony-gannet: changed labels
- 2026-12-02T22:47:01Z plan-loop: changed owner
- 2026-12-02T22:47:01Z plan-loop to-plan → planning
