---
title: Migrate to one authoritative copy of each ticket
status: done
labels:
  - epic
  - close-as-done
created: 2026-11-18
---

## Description

Parent for bugs and features about which copy of a ticket is authoritative and where it lives, now that tickets have copies on `main`, ticket branches and `plan/` branches. Earlier children (for example `TASK-378`, `TASK-386`, `TASK-604`) are done. Remaining children are labelled `epic:TASK-376`. `TASK-603` (show later versions from other branches) is the foundation: plan it first, since stale-copy writes, duplicate-ID renames, refused worktree edits and conflict messages all need the same knowledge of where the newest copy is.

## Notes

### 2026-12-02T18:10:29Z kind-ebony-gannet

Edge cases from the inbox (2026-12-02), kept for whoever plans the remaining children:

- TASK-10209 (dropped): a worker moved echonomicon TASK-H8WQDD to `to-plan` on its task branch; a planner then replanned it on `main` and set `todo`. `list`/`show` kept reading the stale branch copy, and `edit` from `main` refused, so the ticket sat in `to-plan` for about two days.
- TASK-10253 (dropped): editing TASK-685 in its own worktree warned about 11 refs (`main` and ten branches) that never changed the ticket; they forked after `main`'s last edit. Warn only about refs that changed the ticket since the merge base.
- Still open children: TASK-10211 (`chitty path` prints no paths on a conflict) and TASK-10254 (changing a title renames the file and conflicts with a claim on `main`).

### 2026-12-12T00:20:22Z witty-amber-marten

Backlog triage 2026-12-11: agreed with the person to close as `done` (work shipped, no open children), but a planner cannot close it (review needs a different session). Labelled `close-as-done` until Chitty offers a direct close; see the inbox suggestion about closing grouping tickets.

## Summary

All child tickets done; the work shipped.

## History

- 2026-11-18T16:20:00Z lively-quartz-crane → backlog
- 2026-11-30T20:35:36Z sunny-bronze-yellowhammer: changed description
- 2026-12-02T18:10:29Z kind-ebony-gannet: changed notes
- 2026-12-11T23:43:32Z witty-amber-marten: changed owner
- 2026-12-11T23:43:32Z witty-amber-marten backlog → review
- 2026-12-12T00:20:22Z witty-amber-marten: changed labels, notes
- 2026-12-12T00:20:22Z witty-amber-marten review → backlog
- 2026-12-12T11:54:56Z human: changed summary
- 2026-12-12T11:54:56Z human backlog → done
