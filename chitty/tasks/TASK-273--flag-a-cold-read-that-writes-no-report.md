---
title: Flag a cold read that writes no report
status: dropped
labels:
  - epic:TASK-259
depends_on:
  - TASK-272
  - TASK-289
created: 2026-11-11
---

## Description

- If `.docs/cold-read/<ID>.md` is missing after the agent exits, `chitty run` still moves the ticket to `planning`, adds the note "Cold read on `cold-read/<id>/<n>` produced no report", reports the error through `error_reporter` (TASK-289) with the ticket, branch and exit code, and exits non-zero.
- Leaving the ticket in `cold-read` would make every run retry it.

## Summary

Cold reads now run through chitty cold-read with a configured command (TASK-10079, TASK-10080), not as chitty run jobs. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T13:21:09Z vivid-yellowhammer → backlog
- 2026-11-11T16:18:06Z vivid-yellowhammer: changed dependencies, description
- 2026-11-11T18:50:30Z vivid-yellowhammer: changed description
- 2026-11-30T19:13:27Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T19:13:27Z sunny-bronze-yellowhammer backlog → dropped
