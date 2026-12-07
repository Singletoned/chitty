---
title: 'Flaky tests are bugs: say so in the work and review guides'
status: planning
labels:
  - untestable
  - guide
  - epic:TASK-10152
owner: plan-loop
created: 2026-11-22
---

## Description

The person's rule: a test that passes and fails on the same code is a bug, in the code or in the test. Never rerun to get a pass. Say so in the work and review guides (`src/chitty/roles/work.md`, `review.md`): record the failing input and output, and file a bug ticket if the flake is outside the ticket's change. Guides reach every repository, so keep the wording general.

## History

- 2026-11-22T17:16:40Z plucky-umber-wren → backlog
- 2026-11-30T20:30:07Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:45Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:49Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:31Z sunny-bronze-yellowhammer: changed title
- 2026-11-30T22:11:33Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T22:12:08Z sunny-bronze-yellowhammer: changed title
- 2026-12-01T16:41:47Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-07T21:36:59Z plucky-ebony-falcon: changed owner
- 2026-12-07T21:41:51Z plan-loop: changed owner
- 2026-12-07T21:41:51Z plan-loop to-plan → planning
