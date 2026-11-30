---
title: Check whether a conflict-resolved merge hides a ticket
status: dropped
labels:
  - epic:TASK-376
priority: low
created: 2026-11-05
---

## Description

Raised by the cold read of `TASK-184` on 2026-11-05, reasoned from the code and not reproduced. `git log --name-only` prints nothing for a merge commit, so a ticket whose latest blob comes from a conflict-resolved merge matches no listed commit's blob, and `historical_files` in `src/chitty/git.py` may skip it silently. Reproduce it before deciding anything.

## Summary

Obsolete: `git.historical_files` was deleted by TASK-386. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-05T12:06:16Z mellow-newt → backlog
- 2026-11-11T10:17:49Z vivid-yellowhammer: changed parent
- 2026-11-30T20:30:50Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:10:58Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T22:10:58Z sunny-bronze-yellowhammer backlog → dropped
