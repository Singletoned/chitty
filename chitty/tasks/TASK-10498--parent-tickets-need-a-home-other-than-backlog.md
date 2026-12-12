---
title: Parent tickets need a home other than `backlog`
status: dropped
created: 2026-12-12
moved_from: TASK-KAKVFW
---

## Description

Parent tickets (label `#parent`, children tied by `epic:<ID>` labels) currently have nowhere sensible to live. In `todo` the runner picks them up and a worker can only move them to `blocked` (TASK-10260, 2026-12-12), which then looks to the person like a stuck ticket. So TASK-10151, TASK-10152, TASK-10153 and now TASK-10260 sit in `backlog`. But the person says `backlog` is where things go to be forgotten: a parent is active work in progress, and parking it there hides it and its progress. Wanted: parents stay visible as live work, are never picked by the runner, show how many children are still open (or "waits on" its children), and close, or prompt the person to close them, when every child is done or dropped. Related suggestion: "Never pick a `#parent` ticket for work".

## Notes

### 2026-12-12T21:48:28Z golden-jade-jay

Suggestion origin: chitty

## Summary

No change needed (decided with the person, 2026-12-12): a ticket that really waits for others says so with `depends_on`, set when the tickets are planned, which `chitty next` already honours. A `#parent` ticket with no work of its own is only a heading for its `epic:` label; it is harmless in `backlog` and needs no special handling.

## History

- 2026-12-12T21:48:28Z golden-jade-jay → backlog
- 2026-12-12T21:48:28Z golden-jade-jay: changed notes
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-KAKVFW
- 2026-12-12T22:27:17Z golden-jade-jay: changed summary
- 2026-12-12T22:27:17Z golden-jade-jay backlog → dropped
