---
title: Token-efficient output for LLM agents
status: planning
labels:
  - cli
  - workflow
  - epic:TASK-10150
priority: medium
owner: plan-loop
created: 2026-11-13
moved_from: TASK-Y9C6E6
---

## Description

Agents read Chitty output on every step, so every token counts. Make inspection output (`chitty list`, `chitty show`, `chitty inbox`) as token-efficient as possible for LLM agents: no decoration, short field names, nothing the agent does not need. Keep the human-facing default and the JSON contract unchanged. Decide when planning whether this is an option, a format chosen automatically in agent sessions, or a change to the default.

## Acceptance Criteria

- [ ] chitty list, chitty show, and chitty inbox accept --llm-friendly.
- [ ] Compact output preserves the normal records, ordering, statuses, priorities, labels, and suggestion content without decorative headings.
- [ ] The format has documented truncation and field-selection rules and remains human-readable text.
- [ ] JSON output remains the machine-readable contract and is unchanged.
- [ ] Tests lock down stable output and option behavior for each supported command.

## Notes

Triage 2026-11-24, merged from TASK-673 (circuitry): `chitty show CIRCUIT-106` printed 18,415 bytes, mostly `## Notes` and `## History`, which capped tool output truncates in the middle. Ideas: `--brief`, `--no-history`, `--latest-notes N`, or leave History out unless `--full` is passed.

## History

- 2026-11-13T19:52:04Z zesty-umber-puffin → backlog
- 2026-11-24T22:40:09Z zesty-coral-newt: changed notes
- 2026-11-30T20:30:26Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:58Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:26Z sunny-bronze-yellowhammer: changed title
- 2026-11-30T22:11:28Z sunny-bronze-yellowhammer: changed description
- 2026-12-01T16:40:06Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:42:46Z sunny-bronze-yellowhammer: renumbered from TASK-Y9C6E6
- 2026-12-01T16:53:05Z plan-loop: changed owner
- 2026-12-01T16:53:05Z plan-loop to-plan → planning
