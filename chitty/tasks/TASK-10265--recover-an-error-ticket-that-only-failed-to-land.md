---
title: Recover an `error` ticket that only failed to land
status: planning
labels:
  - epic:TASK-10154
created: 2026-12-03
moved_from: TASK-Y3Y5N6
---

## Description

A ticket whose review passed but whose landing failed for a reason outside it (for example echonomicon TASK-199, stopped by a dirty main checkout on 2026-11-24) sits in `error`. The only ways back are a new review or `chitty run --errors`, which starts a repair agent for something that needs none. Moving it with `-s review` also counts the caller as having worked on it, so the same caller cannot then pass the review. Options raised: a deterministic way to rerun only the rebase, check and fast-forward for a ticket whose latest review passed; or not counting a bare move to `review` as work. Split from TASK-679, which stops this cause from reaching `error` in future.

## History

- 2026-12-03T08:11:41Z plan-loop → backlog
- 2026-12-03T08:13:04Z plan-loop: renumbered from TASK-Y3Y5N6
- 2026-12-05T09:03:47Z mellow-ginger-raven backlog → planning
