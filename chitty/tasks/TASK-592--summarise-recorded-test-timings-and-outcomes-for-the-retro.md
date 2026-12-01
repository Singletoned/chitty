---
title: Summarise recorded test timings and outcomes for the retro
status: planning
labels:
  - epic:TASK-10152
priority: next
owner: plan-loop
depends_on:
  - TASK-591
created: 2026-11-22
---

## Description

Planner, 2026-11-27: a script (for example `scripts/test_timings.py`) reading the JUnit XML reports that `TASK-591` saves in `.git/chitty/test-runs/` (one per run, named `<UTC time>-<tier>-<commit>.xml`): slowest tests by median and their trend, and tests that both passed and failed at the same commit (evidence of a flaky test or a real intermittent bug). Make the summary a pure function with properties. Add a step to the retro in `docs/plan/pipeline-and-feedback.md`.

## History

- 2026-11-22T17:16:34Z plucky-umber-wren → backlog
- 2026-11-27T13:26:58Z youthful-ebony-adder: changed description
- 2026-11-30T20:30:00Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:44Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:23Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:07Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:35:16Z plan-loop: changed owner
- 2026-12-01T14:35:16Z plan-loop to-plan → planning
