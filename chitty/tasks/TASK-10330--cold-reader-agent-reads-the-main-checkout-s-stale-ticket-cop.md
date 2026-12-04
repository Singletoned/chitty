---
title: Cold-reader agent reads the main checkout's stale ticket copy
status: backlog
created: 2026-12-04
---

## Description

In plan-loop for TASK-10245 (2026-12-04), the Claude cold-reader subagent, given only the ticket ID, read the ticket from the main checkout, where it still had no criteria, not from the plan worktree that held the edited ticket. It reported 'no Acceptance Criteria' and re-raised points already fixed, which cost a whole extra cold-read round. Fix idea: have the cold-reader prompt or chitty guide cold-read print the worktree path holding the ticket's newest copy and tell the reader to run every command there.

## Notes

### 2026-12-04T20:05:28Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:28Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
