---
title: Investigate intermittent concurrent reviewer test timeout
status: backlog
created: 2026-12-07
moved_from: TASK-PEHZBF
---

## Description

Landing TASK-10383 on Linux failed when test_concurrent_reviewers_take_different_tickets timed out waiting 60 seconds for both agents to start; the full suite subsequently passed locally. The timeout hides the reviewer subprocess output, making the cause difficult to diagnose. Investigate the intermittent failure and improve diagnostics.

## Notes

### 2026-12-07T21:40:19Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:19Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PEHZBF
