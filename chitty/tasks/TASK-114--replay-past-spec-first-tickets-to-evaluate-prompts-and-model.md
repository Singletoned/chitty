---
title: Replay past spec-first tickets to evaluate prompts and models
status: dropped
labels:
  - epic:TASK-10151
priority: low
created: 2026-11-03
---

## Description

Small projects never produce enough tickets to measure whether a prompt or model change helped. A spec-first ticket is a ready-made benchmark: rerun its work stage from the base commit in a scratch worktree, with the spec tests as the oracle, and record pass or fail, retries and cost. Use it to test a change before adopting it, and to try removing rules. Needs several finished `spec-first` tickets first. This probably belongs beside Chitty rather than in it.

## Summary

Speculative: needs many finished spec-first tickets, and probably belongs beside Chitty. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-03T10:27:50Z lively-panda → backlog
- 2026-11-03T10:28:29Z lively-panda: changed dependencies
- 2026-11-11T10:17:18Z vivid-yellowhammer: changed parent
- 2026-11-11T10:18:15Z vivid-yellowhammer: changed dependencies
- 2026-11-30T20:30:33Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:07Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:15Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T22:11:15Z sunny-bronze-yellowhammer backlog → dropped
