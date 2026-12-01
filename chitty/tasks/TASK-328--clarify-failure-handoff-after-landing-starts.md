---
title: Clarify failure handoff after landing starts
status: planning
labels:
  - epic:TASK-10154
owner: plan-loop
created: 2026-11-13
---

## Description

Investigate failure handling once landing begins. `src/chitty/run.py` can fail after advancing main or while removing a worktree or branch; a handoff that assumes landing made no changes may misrepresent state. Establish the actual failure boundaries with real repositories, then specify safe recovery and split further if needed before implementation.

## History

- 2026-11-13T23:28:01Z mellow-umber-lapwing → backlog
- 2026-11-13T23:28:34Z mellow-umber-lapwing: changed description
- 2026-11-30T20:31:20Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:14Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:58Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:13:53Z plan-loop: changed owner
- 2026-12-01T23:13:53Z plan-loop to-plan → planning
