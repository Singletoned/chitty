---
title: Make triaging pulled suggestions easier (parent)
status: done
labels:
  - close-as-done
created: 2026-11-23
---

## Description

The person asked (2026-11-23) for pulling from the inbox to be made easier. Triaging 20 suggestions on 2026-11-23 showed where the effort went:

1. Finding duplicates by hand. Most of the work was checking each suggestion against existing tickets: 7 of 20 were already done or ticketed (for example TASK-618 was done as TASK-545; TASK-616 duplicated TASK-424 and TASK-487). This needed many `chitty list --all` and title greps.
2. Discarding a duplicate takes a note plus `chitty archive` per ticket, with no status that says "not doing this" (TASK-599 adds `dropped`).
3. Pulled tickets keep the raw suggestion title, sometimes a sentence or a pasted path (for example `Running check in /Users/.../task-4... isn't very helpful...`), and every one needs retitling while planning.
4. Each `chitty list` took about 12 seconds in this repository (TASK-598 covers scanning once per command).

Children: show possible duplicates for each suggestion; (later, after TASK-599) let triage drop a duplicate in one command. Keep the command surface small: improve `chitty inbox` and `--pull` output rather than adding commands.

## Notes

### 2026-12-12T00:20:26Z witty-amber-marten

Backlog triage 2026-12-11: agreed with the person to close as `done` (work shipped, no open children), but a planner cannot close it (review needs a different session). Labelled `close-as-done` until Chitty offers a direct close; see the inbox suggestion about closing grouping tickets.

## Summary

All child tickets done; the work shipped.

## History

- 2026-11-23T10:41:17Z witty-russet-gannet → backlog
- 2026-12-11T23:55:29Z witty-amber-marten: changed owner
- 2026-12-11T23:55:29Z witty-amber-marten backlog → review
- 2026-12-12T00:20:26Z witty-amber-marten: changed labels, notes
- 2026-12-12T00:20:26Z witty-amber-marten review → backlog
- 2026-12-12T11:55:00Z human: changed summary
- 2026-12-12T11:55:00Z human backlog → done
