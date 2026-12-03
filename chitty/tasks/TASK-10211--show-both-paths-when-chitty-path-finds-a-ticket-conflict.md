---
title: Show both paths when chitty path finds a ticket conflict
status: planning
labels:
  - bug
  - epic:TASK-376
owner: plan-loop
created: 2026-12-02
---

## Description

While reconciling existing ticket branches with a newly landed plan, chitty path TASK-H8WQDD failed with the correct ambiguity warning but printed neither file path. Merge repair needs the paths even when the authoritative ticket version is ambiguous. Include branch-qualified paths in that error, or provide an explicit ref selector.

## Notes

### 2026-12-02T15:48:15Z kind-ebony-gannet

Suggestion origin: echonomicon

## History

- 2026-12-02T15:48:15Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:15Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:20Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:00Z kind-ebony-gannet: changed labels
- 2026-12-03T19:43:34Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T19:54:35Z plan-loop: changed owner
- 2026-12-03T19:54:35Z plan-loop to-plan → planning
