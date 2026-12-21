---
title: Retire the old `HUMAN-` and `BACKLOG-` ticket folders
status: planning
created: 2026-12-21
moved_from: TASK-H66BJF
---

## Description

The internal ticket-folder concept (`Context` and `discovered_contexts()` in `src/chitty/store.py`) survives "Remove contexts (parent)" (`TASK-262`) mainly so that tickets in old folders such as `chitty/human/` and `chitty/backlog/` can still be read, edited and archived ("Edit and archive tickets in unconfigured directories under `chitty/`", `TASK-280`). If no repository has such folders, most of that code can go.

On 2026-12-21 this repository had `chitty/human/` with 8 tickets and 9 archived, and `chitty/backlog/` with 1 ticket. Other repositories that use Chitty may have them too.

Open for the planner:
- How to empty the folders: archive them, or move the live ones into `chitty/tasks/` with new IDs. Moving is a renumber, so references would need to resolve, as `moved_from` and `old_prefixes` already allow.
- Whether `chitty init` or `chitty fix` should do this for every repository, or each one by hand.
- Which code then goes (unconfigured-folder support from `TASK-280` and `discovered_contexts()`) and which old-config clean-up stays.

Recommended on 2026-12-21: do this after "Remove \"context\" from user-facing text". It shrinks "Rename the internal `Context` class".

## History

- 2026-12-21T19:41:12Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-H66BJF
- 2026-12-21T20:42:06Z plan-loop to-plan → planning
