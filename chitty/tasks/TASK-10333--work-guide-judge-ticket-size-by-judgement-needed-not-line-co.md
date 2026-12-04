---
title: "Work guide: judge ticket size by judgement needed, not line count"
status: planning
created: 2026-12-04
---

## Description

Workers returned `TASK-10195` (convert plain `TestCase` classes in 49 test files to pytest functions) and `TASK-498` to `to-plan` as too large, citing line counts (5,680 and 1,412 lines). The human said the rewrites are mechanical, and a single session then did `TASK-10195` in about 10 minutes: six parallel sub-agents on disjoint file sets, nearly all of it scripted dedenting, with test counts unchanged and `make check test` green. Each bounce cost a planning round and a human approval.

Suggested change: in `src/chitty/roles/` work guide, under "Return to `-s to-plan` only for real blockers", say that size means the number of independent decisions, not lines touched; a large mechanical rewrite that can be scripted or split across files within the session is not too large. Cut an equal amount elsewhere to keep the guide short.

## Notes

### 2026-12-04T20:05:29Z sunny-fawn-kestrel

Suggestion origin: chitty

## History

- 2026-12-04T20:05:29Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:29Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:18Z sunny-fawn-kestrel backlog → planning
