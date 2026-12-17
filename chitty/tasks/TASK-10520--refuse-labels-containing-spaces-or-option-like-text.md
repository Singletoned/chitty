---
title: Refuse labels containing spaces or option-like text
status: planning
labels:
  - bug
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-RMT953
---

## Description

In echonomicon, a zsh script ran chitty add with an unsplit variable, so --label received ' epic:s3-episode-storage -s planning -p medium' as one value. Chitty accepted it: five tickets got that label, status todo instead of planning, and no priority, and the next chitty cold-read failed for all five ('is todo in this checkout'). Repair took an edit per ticket. Labels with whitespace or a leading dash are never intended; refuse them at the boundary with a clear error.

## Notes

### 2026-12-16T20:54:55Z golden-white-urchin

Suggestion origin: echonomicon

## History

- 2026-12-16T20:54:53Z golden-white-urchin → backlog
- 2026-12-16T20:54:55Z golden-white-urchin: changed notes
- 2026-12-16T20:59:02Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:02Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-RMT953
- 2026-12-17T11:18:57Z plan-loop: changed owner
- 2026-12-17T11:18:57Z plan-loop to-plan → planning
