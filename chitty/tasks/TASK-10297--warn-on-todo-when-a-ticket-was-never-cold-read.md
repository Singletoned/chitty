---
title: Warn on `todo` when a ticket was never cold-read
status: dropped
labels:
  - bug
created: 2026-12-03
moved_from: TASK-GQD3QZ
---

## Description

In shelfpath, an agent moved tickets to `todo` before their cold read. `chitty guide cold-read` then refused them, so four readers ran without the guide. `chitty edit <ID> -s todo` gave no sign that the tickets had never been in `cold-read`.

Suggested: print a warning when an edit moves a ticket to `todo`, its History has no move into `cold-read`, it is not labelled `untestable`, and the actor is not `human`. Split from TASK-10208.

Open: seen once so far; check for more cases before building it.

## Summary

Backlog triage 2026-12-11, agreed with the person: seen once; raise again if it recurs.

## History

- 2026-12-03T19:52:57Z plan-loop → backlog
- 2026-12-03T19:54:17Z plan-loop: renumbered from TASK-GQD3QZ
- 2026-12-12T00:09:12Z witty-amber-marten: changed summary
- 2026-12-12T00:09:12Z witty-amber-marten backlog → dropped
