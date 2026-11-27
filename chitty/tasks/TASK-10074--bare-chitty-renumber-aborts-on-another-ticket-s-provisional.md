---
title: Bare chitty renumber aborts on another ticket's provisional ID
status: backlog
created: 2026-11-27
---

## Description

2026-11-26, on a plan/ branch rebased onto main: bare `chitty renumber` failed with 'cannot renumber TASK-YST8KG: TASK-660 links to it in depends_on' and renumbered nothing, although my own provisional TASK-KEGB2N had no links. Renumbering it by path worked. One unrelated provisional ticket on main blocks every planner's bare renumber. Either renumber the rest and report the refused one, or rewrite the depends_on link (renumber already rewrites references for a unique ID). Related: TASK-WPDMDY.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:13Z mellow-amber-wren → backlog
- 2026-11-27T08:49:14Z mellow-amber-wren: changed notes
