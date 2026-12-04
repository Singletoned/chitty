---
title: "Pi extension left over: warn in `--check-setup`"
status: dropped
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10217
created: 2026-12-03
moved_from: TASK-YDNSM2
---

## Description

Split from `TASK-10217`. `chitty run --check-setup` could warn when `chitty.ts` exists in Pi's `extensions` directory and a Pi command lacks `--no-extensions`; the setup guide asks agents to inspect this by hand. To settle: `TASK-321` decided that `chitty init` never inspects Pi files, so is a read-only warning here wanted, or should the old-extension advice simply be dropped once old installations are cleaned up?

## Summary

The person decided (2026-12-04) to remove `chitty run --check-setup` (TASK-10324), so this follow-on is not needed.

## History

- 2026-12-03T20:10:29Z plan-loop → backlog
- 2026-12-03T20:14:51Z plan-loop: renumbered from TASK-YDNSM2
- 2026-12-04T11:29:47Z plan-loop: changed summary
- 2026-12-04T11:29:47Z plan-loop backlog → dropped
