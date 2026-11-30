---
title: Re-cold-read dependent tickets when contracts complete
status: dropped
labels:
  - workflow
  - planning
  - epic:TASK-284
priority: medium
created: 2026-11-13
moved_from: BACKLOG-17276371
provisional: true
---

## Description

A ticket cold-read before an architecture or specification dependency completes may rely on a contract that later changes.

## Acceptance Criteria

- [ ] A dependency completion can mark eligible dependent tickets as requiring a fresh cold read.
- [ ] A dependent ticket requiring a fresh cold read is excluded from todo and doing selection until the cold read is complete.
- [ ] The fresh cold read receives the completed dependency output and records its result in ticket history.
- [ ] Tickets without the relevant dependency relationship keep their existing workflow.

## Summary

One line with no evidence; cold reads are capped at 1-2 rounds. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-13T19:51:57Z zesty-umber-puffin → backlog
- 2026-11-30T20:31:07Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:43Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T22:11:43Z sunny-bronze-yellowhammer backlog → dropped
