---
title: Give untestable tickets a direct path to done after a human-approved landing
status: planning
labels:
  - epic:TASK-10148
priority: medium
owner: plan-loop
created: 2026-11-25
moved_from: TASK-W8FA7M
---

## Description

Untestable tickets skip work review (docs/plan/pipeline-and-feedback.md), but chitty still requires doing -> review -> done with a note starting 'Reviewed:'. On 2026-11-24 an agent implemented TASK-655 and TASK-642 (both untestable), the person fast-forwarded main, and then the person had to run four commands per ticket, and the first try failed with: 'moving review -> done requires --note starting Reviewed:'. The agent was also blocked by its permission classifier from doing these steps itself, because it looked like self-approval. Possible fix: one command that lands an untestable ticket and records who approved it, or let 'done' accept a 'Landed:' note for untestable tickets.

## Notes

Suggestion origin: chitty

## History

- 2026-11-25T22:28:36Z calm-ochre-quail → backlog
- 2026-11-25T22:28:38Z calm-ochre-quail: changed notes
- 2026-11-25T22:34:30Z calm-ochre-quail: changed priority
- 2026-11-25T22:35:12Z calm-ochre-quail: renumbered from TASK-W8FA7M
- 2026-11-30T20:30:15Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:57Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:04Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:50:17Z plan-loop: changed owner
- 2026-12-01T16:50:17Z plan-loop to-plan → planning
