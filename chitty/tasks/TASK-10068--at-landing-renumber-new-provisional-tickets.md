---
title: At landing, renumber new provisional tickets
status: planning
created: 2026-11-27
---

## Description

Decided (the person, 2026-11-26): sequential numbers are for humans, who start dealing with a ticket when it first reaches `main`. So at landing, renumber new provisional tickets: those the landing branch adds.

Today the landing renumber (`TASK-10052`, formerly `TASK-V4NQEM`) renumbers every provisional ticket in the tree. On 2026-11-26 that stopped `chitty run`: `Error: cannot renumber TASK-YST8KG: TASK-660 links to it in depends_on`. `TASK-YST8KG` was already on `main`; off `main`, tickets unchanged from `main` have `source_of` = `main`, so `_plan_provisional_renumbering` (`src/chitty/store.py`) treats them as not writable and `_guard_untouched_disk_links` refuses. It also renumbered tickets that were already `done` (`TASK-A48DB7` -> `TASK-10042`), so their old IDs in notes and suggestions stopped resolving.

Provisional tickets also reach `main` by `chitty inbox --pull` (it created `TASK-YST8KG` in commit `9fc246a5`) and by plan branches landed by hand (until `chitty land`, `TASK-340`).

Unblocked by hand on 2026-11-26 by running `chitty renumber` in the main checkout (commit `eef3c98e`, 17 tickets).

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:05Z mellow-amber-wren → backlog
- 2026-11-27T08:49:06Z mellow-amber-wren: changed notes
- 2026-11-27T08:49:50Z mellow-amber-wren backlog → planning
