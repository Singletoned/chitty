---
title: Timeout descendant cleanup test intermittently fails under parallel check
status: planning
created: 2026-11-27
---

## Description

TASK-653 review check failed in TestDirectAgentTimeout.test_descendant_gets_grace_period_after_agent_exits: cleanup marker was absent under parallel pytest, although the preceding full make check passed. Investigate timing and make the test deterministic.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:48:58Z mellow-amber-wren → backlog
- 2026-11-27T08:49:00Z mellow-amber-wren: changed notes
- 2026-11-27T12:03:32Z eager-bronze-dormouse backlog → planning
