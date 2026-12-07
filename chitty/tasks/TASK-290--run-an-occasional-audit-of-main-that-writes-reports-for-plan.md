---
title: Run an occasional audit of `main` that writes reports for planning
status: dropped
labels:
  - epic:TASK-10152
  - owner:plan-loop
created: 2026-11-11
---

## Description

- An occasional pass on `main`, run by hand, writes security and test-quality reports for a planner to read and turn into tickets.
- Scanners live in taidy (`taidy security`, suggested 2026-11-11). `make audit` (TASK-291) writes its findings to a report.
- Mutation testing is a separate `make mutate`, run overnight (TASK-295).

## Summary

TASK-290 has no work of its own. Its description only points at its two children: `make audit` from `taidy security` (TASK-291) and `make mutate` for mutation testing (TASK-295). Both carry the `epic:TASK-290` label and their own criteria.

There is nothing a worker could build or a reviewer could check here, so it should not go to `todo`. I recommend dropping it, or moving it to `backlog` with the `parent` label like the other parent tickets (for example TASK-10152, which it already sits under).

TASK-291 still waits on taidy: the installed `taidy` has no `security` command yet (checked 2026-12-01).

## History

- 2026-11-11T16:18:07Z vivid-yellowhammer → backlog
- 2026-11-11T18:50:46Z vivid-yellowhammer: changed description
- 2026-11-11T18:50:47Z vivid-yellowhammer: changed description
- 2026-11-11T18:50:48Z vivid-yellowhammer: changed notes
- 2026-11-11T18:50:55Z vivid-yellowhammer: changed title
- 2026-11-11T18:59:41Z vivid-yellowhammer: replaced notes; changed description
- 2026-11-16T10:29:03Z intrepid-coral-raven: changed description
- 2026-11-16T10:29:23Z intrepid-coral-raven: changed title
- 2026-11-30T20:30:10Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:08Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:39Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:32:40Z plan-loop: changed owner
- 2026-12-01T22:32:40Z plan-loop to-plan → planning
- 2026-12-01T22:48:19Z human: changed summary
- 2026-12-01T22:48:19Z human planning → dropped
