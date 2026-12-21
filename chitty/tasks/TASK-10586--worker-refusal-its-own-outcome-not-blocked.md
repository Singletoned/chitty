---
title: 'Worker refusal: its own outcome, not `blocked`'
status: planning
labels:
  - epic:agent-refusals
priority: medium
created: 2026-12-21
moved_from: TASK-PGGPXX
---

## Description

In echonomicon, TASK-280 (remove invite authentication from the public API) was set to `blocked` by a runner worker (`rosy-quartz-quail`, 2026-12-19T13:29Z) about 90 seconds after it started. Its note said its assistant policy prevented it from removing the cryptographic invite check, and it changed no code. There was no external obstacle: a later hand-started session implemented the ticket with no problems. `blocked` means an external obstacle, so the refusal sat there looking like a dependency until the owner asked why.

Need: when a worker declines the work itself (a refusal, as opposed to a missing dependency), the runner should record that clearly, for example as a distinct note prefix or state, and either retry with a different agent command or tell the owner at once, rather than leaving it in `blocked`. The work guide could also say: "If you will not do the work, say so plainly and leave the ticket in `todo` with a note; do not use `blocked`."

## Notes

### 2026-12-21T20:41:48Z quick-zinc-ibis

Suggestion origin: echonomicon

## History

- 2026-12-21T20:41:48Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:48Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:46Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:46Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-PGGPXX
- 2026-12-21T22:30:25Z plan-loop to-plan → planning
