---
title: '`chitty check` should accept a ticket ID'
status: dropped
created: 2026-12-04
---

## Description

Running `chitty check TASK-10075` in a plan worktree failed with 'TASK-10075: not a task file in any chitty context'; it only takes paths. Every other ticket command takes an ID, so a planner reaches for the ID first and has to retry with a glob. Accept IDs (resolved like `chitty show`) as well as paths.

## Notes

### 2026-12-04T20:05:32Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Already works: `chitty check TASK-10342` accepts IDs and exits 0.

## History

- 2026-12-04T20:05:32Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:32Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:51Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:51Z sunny-fawn-kestrel backlog → dropped
