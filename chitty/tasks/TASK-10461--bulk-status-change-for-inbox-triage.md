---
title: Bulk status change for inbox triage
status: backlog
created: 2026-12-11
moved_from: TASK-P2C96A
---

## Description

Triaging a 24-item inbox on 2026-12-09 meant 18 separate `chitty edit <ID> -s dropped --summary ...` calls plus 5 `-s to-plan` calls in one plan worktree. Each autocommits and took about 7 seconds, so the batch ran over 2 minutes and hit the agent's tool timeout. Twelve of the drops shared one summary. Options: let `chitty edit` take several IDs for status/summary edits (one commit), or let `chitty inbox --dismiss` work after a pull. Cost: a timed-out command and waiting.

## Notes

### 2026-12-11T09:39:31Z youthful-russet-wren

Suggestion origin: chitty

## History

- 2026-12-11T09:39:31Z youthful-russet-wren → backlog
- 2026-12-11T09:39:31Z youthful-russet-wren: changed notes
- 2026-12-11T09:40:10Z youthful-russet-wren: changed priority
- 2026-12-11T09:40:14Z youthful-russet-wren: changed priority
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-P2C96A
