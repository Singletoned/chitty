---
title: Show the ends of blocked-task chains
status: planning
labels:
  - needs-discussion
  - epic:TASK-70
owner: plan-loop
depends_on:
  - TASK-70
created: 2026-11-01
---

## Description

Add a view that shows, for each blocked or waiting task, the workable tasks at the end of its chain, following `depends_on` links. Today finding out why a task is held up means `chitty show` on each task in turn, which is slow when chains are long (A waits on B, B on C, C is in review). Something like `chitty list --blocked-by` or a `chitty blockers` command; it would also help to rank the end tasks by how many tasks each one frees, so the most valuable next action is obvious. Stale blocks are handled by TASK-70.

Example from circuitry on 2026-10-31, produced by a throwaway script over `chitty list --all --json`:

    CIRCUIT-67 Transition the public site to the catalogue design
        end:      CIRCUIT-78 [review] Rebuild the map from real Natural Earth coastline data
    CIRCUIT-80 Make location search the site's front door
        end:      CIRCUIT-82 [review] Filter nearby results by date and distance
    CIRCUIT-84 Design the search results page in the catalogue style
        end:      CIRCUIT-82 [review] Filter nearby results by date and distance

That showed at a glance that three held-up tasks came down to two reviews. Deduplicate end tasks reached by more than one path.

## Notes

Suggestion origin: circuitry

Backlog triage, 2026-11-30: near-duplicate of `TASK-565` (rank tickets by how many they unblock). Merge them when planning.

## History

- 2026-11-01 → backlog
- 2026-11-11T10:17:06Z vivid-yellowhammer: changed labels
- 2026-11-30T20:30:53Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:44Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:38:15Z sunny-bronze-yellowhammer: replaced notes
- 2026-12-01T16:40:11Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:57:59Z plan-loop: changed owner
- 2026-12-01T16:57:59Z plan-loop to-plan → planning
- 2026-12-01T17:43:09Z plan-loop: changed owner
- 2026-12-01T17:43:09Z plan-loop planning → to-plan
- 2026-12-01T20:04:45Z plan-loop: changed owner
- 2026-12-01T20:04:45Z plan-loop to-plan → planning
