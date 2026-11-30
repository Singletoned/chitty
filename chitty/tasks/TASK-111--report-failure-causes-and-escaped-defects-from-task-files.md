---
title: Report failure causes and escaped defects from task files
status: dropped
labels:
  - epic:TASK-10151
priority: medium
created: 2026-11-03
---

## Description

Retros need the causes and escapes described in `PLAN.md` without an agent re-reading every ticket. During the pilot these are conventions: `Review failed (<cause>): ...` notes, and a bug ticket with label `escape` and a note naming its source ticket. Decide from the first two retros whether they need structured fields, then add one small read-only report: first-pass yield, failures by cause, escapes, retries per ticket.

No new store: the data comes from task files, and `archive = "delete"` repositories need a stated answer, since deleting removes History.

## Notes

The report should also read the `TASK-127` log, for cost per accepted ticket including retries.

## Summary

Obsolete pilot ticket relying on `PLAN.md`, which no longer exists; retro work sits under TASK-10151. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-03T10:27:48Z lively-panda → backlog
- 2026-11-03T10:28:28Z lively-panda: changed dependencies
- 2026-11-03T16:46:08Z lively-panda: changed notes
- 2026-11-11T10:17:15Z vivid-yellowhammer: changed parent
- 2026-11-11T10:18:13Z vivid-yellowhammer: changed dependencies
- 2026-11-30T20:30:27Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:52Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:06Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T22:11:06Z sunny-bronze-yellowhammer backlog → dropped
