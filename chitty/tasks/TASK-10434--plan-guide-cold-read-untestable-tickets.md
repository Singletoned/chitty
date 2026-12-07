---
title: 'Plan guide: cold-read `untestable` tickets'
status: todo
labels:
  - epic:owner-labels
  - untestable
created: 2026-12-07
moved_from: TASK-ANBAD4
---

## Description

The plan guide (`src/chitty/roles/plan.md`, lines 9-11) tells planners to give an `untestable` ticket the owner `untestable` and to skip its cold read. Both are rules hard-coded to one label:

- The owner is no longer needed: from `TASK-10390` the label alone describes the ticket, and `[label_owners]` (`TASK-10437`) decides who works and reviews it.
- A ticket that cannot be tested still has to say clearly what to change, and a cold read is how planning checks that.

Delete "Set its owner to `untestable` too and skip the cold read." Keep the rest of the paragraph: when to use the label, describe the change and why, criteria are optional, and the note on guide and prompt text. The guide gets shorter. In the `untestable` bullet of `docs/plan/pipeline-and-feedback.md`, change "get the label and owner `untestable`" (line 10) to "get the label `untestable`" and delete "They skip cold reads." (line 15).

## History

- 2026-12-07T21:38:43Z plucky-ebony-falcon → planning
- 2026-12-07T21:39:25Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:05Z plucky-ebony-falcon: changed description
- 2026-12-07T21:40:05Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:41:06Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-ANBAD4
