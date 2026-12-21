---
title: '`chitty land`: print renumbered IDs'
status: planning
priority: medium
created: 2026-12-21
moved_from: TASK-F84NGH
---

## Description

In echonomicon on 2026-12-19, a planner created a ticket as provisional TASK-C3XX56 in a plan worktree, and chitty land renumbered it to TASK-292. The land output was only 'landed <sha>', so the agent told the owner TASK-C3XX56, which the owner could not find (it cost a round trip, and a note on another project's ticket held the stale ID). chitty land should print each renumbering, for example 'TASK-C3XX56 -> TASK-292', and ideally warn when notes in the same branch cite a provisional ID that was renumbered. Separately: chitty suggest run in a shell whose cwd was just removed by chitty land fails with a bare 'FileNotFoundError: [Errno 2] No such file or directory'; it should say the current directory no longer exists.

## Notes

### 2026-12-21T20:41:49Z quick-zinc-ibis

Suggestion origin: plinth

## History

- 2026-12-21T20:41:49Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:49Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:48Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:48Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-F84NGH
- 2026-12-21T22:01:48Z plan-loop to-plan → planning
