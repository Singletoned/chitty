---
title: Document cold_read_command in chitty guide setup
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-FQMN2J
---

## Description

In echonomicon, chitty cold-read failed with 'cold_read_command is not configured'. chitty guide setup does not mention cold_read_command, so the planner had to read src/chitty/run.py and docs/plan/config.md to learn it needs {prompt}, runs from the repo root with CHITTY_READ_ONLY=1, and gets no model setting (unlike agent_command with work_model). The planning guide says every ticket must be cold-read but a fresh project has no reader. Suggest: chitty init writes a commented cold_read_command, guide setup explains it (read-only tools, ideally a different model from the planner), and chitty check warns when it is unset.

## Notes

### 2026-12-16T20:55:03Z golden-white-urchin

Suggestion origin: echonomicon

### 2026-12-16T20:59:22Z golden-white-urchin

Triage: `TASK-10205` (done) already makes the unconfigured error name both routes; `chitty guide setup` still does not mention `cold_read_command`.

## History

- 2026-12-16T20:55:02Z golden-white-urchin → backlog
- 2026-12-16T20:55:03Z golden-white-urchin: changed notes
- 2026-12-16T20:59:22Z golden-white-urchin: changed priority, notes
- 2026-12-16T20:59:22Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-FQMN2J
- 2026-12-17T11:31:42Z plan-loop: changed owner
- 2026-12-17T11:31:42Z plan-loop to-plan → planning
