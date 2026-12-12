---
title: Optional due dates on tickets (parent)
status: done
labels:
  - close-as-done
created: 2026-11-23
---

## Description

Parent for due-date support. Requested from a personal todo repository (2026-11-23) that could not adopt Chitty because tickets cannot record a deadline; coding tickets have deadlines too (releases, external dates). The person agreed (2026-11-23) to build it.

Design: an optional frontmatter key `due`, an ISO 8601 date written unquoted like `created`. Children, in order: the key and its validation; setting and clearing it from the CLI and MCP; showing, sorting and filtering by it in `chitty list`. Whether `chitty next` should prefer overdue tickets is left for later.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/todo

### 2026-12-12T00:20:24Z witty-amber-marten

Backlog triage 2026-12-11: agreed with the person to close as `done` (work shipped, no open children), but a planner cannot close it (review needs a different session). Labelled `close-as-done` until Chitty offers a direct close; see the inbox suggestion about closing grouping tickets.

## Summary

All child tickets done; the work shipped.

## History

- 2026-11-23T10:24:16Z witty-russet-gannet → backlog
- 2026-11-23T10:24:18Z witty-russet-gannet: changed notes
- 2026-11-23T10:39:44Z witty-russet-gannet: changed title, description
- 2026-12-11T23:49:25Z witty-amber-marten: changed owner
- 2026-12-11T23:49:25Z witty-amber-marten backlog → review
- 2026-12-12T00:20:24Z witty-amber-marten: changed labels, notes
- 2026-12-12T00:20:24Z witty-amber-marten review → backlog
- 2026-12-12T11:54:58Z human: changed summary
- 2026-12-12T11:54:58Z human backlog → done
