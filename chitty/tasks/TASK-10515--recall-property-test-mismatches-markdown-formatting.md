---
title: Recall property test mismatches Markdown formatting
status: planning
labels:
  - bug
  - epic:TASK-10152
  - owner:plan-loop
priority: high
created: 2026-12-16
moved_from: TASK-Q6Q8SN
---

## Description

make thorough failed in tests/test_recall.py::test_recall_unheld_ticket with status backlog and reason 0\*: expected notes contained 0\* but the CLI produced 0\*. The expected model output is compared with formatted CLI output; account for Markdown formatting or fix the underlying behavior.

## Notes

### 2026-12-16T20:54:57Z golden-white-urchin

Suggestion origin: chitty

## History

- 2026-12-16T20:54:56Z golden-white-urchin → backlog
- 2026-12-16T20:54:57Z golden-white-urchin: changed notes
- 2026-12-16T20:58:38Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:38Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-Q6Q8SN
- 2026-12-17T11:02:31Z plan-loop: changed owner
- 2026-12-17T11:02:31Z plan-loop to-plan → planning
