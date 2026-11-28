---
title: Build the pipeline stages the pilot justifies
status: backlog
labels:
  - epic:TASK-106
priority: medium
depends_on:
  - TASK-109
created: 2026-11-03
---

## Description

Implement whatever the spec-first pilot shows is worth having, starting with the scripted gates. Too large as written: break it down once the pilot reports.

Expected questions: real statuses versus labels; generic stages in `chitty.toml` (this reverses the "Configurable statuses" non-goal) versus a fixed list; where gate commands run; recording skipped stages with a reason; and per-stage agent modes for Pi and Claude Code.

Tickets to absorb, reshape or drop at that point: `TASK-65` (escalate after two failures; adopted by the pilot), `TASK-70`, `TASK-74` (flags), `TASK-71` (renaming `todo` is probably moot), `TASK-76`, `TASK-88` (`next` by stage), `TASK-78` (difficulty labels), `TASK-89`, `TASK-90` (other harnesses) and `TASK-91` (independence).

Orchestration stays out of Chitty: it holds state, gates and evidence, and a harness runs the agents.

## Notes

Revises the line above that orchestration stays out of Chitty. Decided with the human, 2026-11-03: automate as much as possible. Deterministic workflow steps belong in `chitty run`; the boundary is that Chitty never calls a model.

Archived in backlog triage (human approved, 2026-11-11): the spec-first pilot never ran; practice moved on, and TASK-255 is the pipeline change now.

## History

- 2026-11-03T10:27:47Z lively-panda → backlog
- 2026-11-03T10:28:27Z lively-panda: changed dependencies
- 2026-11-03T16:30:17Z lively-panda: changed notes
- 2026-11-11T10:17:02Z vivid-yellowhammer: changed notes
- 2026-11-11T10:17:03Z vivid-yellowhammer backlog → archived
