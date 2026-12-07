---
title: 'Watch: `chitty edit` slow while cold-read agents run'
status: dropped
labels:
  - owner:human
priority: low
created: 2026-11-10
---

## Description

Waiting to see whether this happens again. Do not implement yet; when it recurs, add a note with where and how, then decide.

First seen in mullion (2026-11-09): with five cold-read agents running in worktrees, one batch of `chitty edit` and `chitty note` calls took over two minutes; single calls were usually quick. Undiagnosed; possibly lock or autocommit contention with the readers' `git` commands.

## Summary

Watch ticket: not seen again in three weeks. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-10T14:08:45Z jolly-heron → backlog
- 2026-11-30T19:13:37Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T19:13:37Z sunny-bronze-yellowhammer backlog → dropped
