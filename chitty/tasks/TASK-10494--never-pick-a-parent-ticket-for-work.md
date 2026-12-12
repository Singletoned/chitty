---
title: Never pick a `#parent` ticket for work
status: backlog
created: 2026-12-12
moved_from: TASK-CDF9DT
---

## Description

`chitty run` picked up parent ticket TASK-10260 (labels `#parent`, children tied only by `epic:TASK-10260` labels, no `depends_on`) on 2026-12-12 because it was in `todo`. The worker could only move it to `blocked`, so it then looked to the person like a stuck ticket. Other parents sit in `backlog` and are never picked. Fix at the root: `chitty next`/`chitty run` should skip `#parent` tickets, or a parent should count its unfinished `epic:<ID>` children as unfinished dependencies (shown as "waits on", not `blocked`). Cost: one wasted agent run and a human investigation.

## Notes

### 2026-12-12T21:48:26Z golden-jade-jay

Suggestion origin: chitty

## History

- 2026-12-12T21:48:25Z golden-jade-jay → backlog
- 2026-12-12T21:48:26Z golden-jade-jay: changed notes
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-CDF9DT
