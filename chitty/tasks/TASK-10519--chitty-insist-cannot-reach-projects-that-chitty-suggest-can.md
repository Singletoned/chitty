---
title: chitty insist cannot reach projects that chitty suggest can
status: planning
labels:
  - bug
  - epic:cross-project
  - owner:plan-loop
priority: high
created: 2026-12-16
moved_from: TASK-QS96RR
---

## Description

In echonomicon, chitty insist plinth failed with 'unknown project plinth; known projects: chitty, echonomicon', although plinth has a registered inbox (~/.local/share/chitty/inbox/plinth/repo) and chitty suggest plinth worked. insist only checks shared_state.project_prefixes(), which lists projects with shared ID records; suggest checks inbox registration. A path argument fails the same way. The planner fell back to a suggestion plus a local HUMAN ticket and lost the request ID for depends_on. Make insist accept any project suggest accepts, or say in the error how to register the target for requests.

## Notes

### 2026-12-16T20:54:49Z golden-white-urchin

Suggestion origin: echonomicon

## History

- 2026-12-16T20:54:47Z golden-white-urchin → backlog
- 2026-12-16T20:54:49Z golden-white-urchin: changed notes
- 2026-12-16T20:58:48Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:48Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QS96RR
- 2026-12-17T11:05:26Z plan-loop: changed owner
- 2026-12-17T11:05:26Z plan-loop to-plan → planning
