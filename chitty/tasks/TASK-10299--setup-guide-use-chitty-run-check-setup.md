---
title: 'Setup guide: use `chitty run --check-setup`'
status: dropped
labels:
  - untestable
  - epic:TASK-10260
depends_on:
  - TASK-10217
created: 2026-12-03
moved_from: TASK-PZGJGW
---

## Description

`chitty run --check-setup` (TASK-10217) does in one command what `src/chitty/roles/setup.md` step 4 describes. Replace the bullet starting "Before declaring the runner ready" with: "Before declaring the runner ready, run `chitty run --check-setup` and fix what it reports. It runs `setup` and `check` in a throwaway worktree and starts no agent." The guide gets shorter. This covers the setup-guide part of `TASK-10294`.

## Summary

The person decided (2026-12-04) to remove `chitty run --check-setup` (TASK-10324), so this follow-on is not needed.

## History

- 2026-12-03T20:10:27Z plan-loop → planning
- 2026-12-03T20:10:50Z plan-loop: changed description
- 2026-12-03T20:12:37Z plan-loop planning → to-approve
- 2026-12-03T20:14:51Z plan-loop: renumbered from TASK-PZGJGW
- 2026-12-04T11:29:43Z plan-loop: changed summary
- 2026-12-04T11:29:43Z plan-loop to-approve → dropped
- 2026-12-07T21:37:33Z plucky-ebony-falcon: changed owner
