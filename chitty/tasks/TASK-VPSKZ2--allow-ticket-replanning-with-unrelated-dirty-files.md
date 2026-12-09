---
title: Allow ticket replanning with unrelated dirty files
status: dropped
created: 2026-12-09
provisional: true
---

## Description

A worker found contradictory acceptance criteria but chitty edit -s to-plan refused because an unrelated pre-existing chitty.toml formatting change made the worktree dirty. Ticket instructions forbid editing that file, so the worker could not hand the ticket back for planning.

## Notes

### 2026-12-09T21:08:18Z quick-white-gannet

Suggestion origin: circuitry

## Summary

Cause was formatter churn on chitty.toml, removed by TASK-10448; refusing status changes in a dirty worktree is deliberate.

## History

- 2026-12-09T21:08:17Z quick-white-gannet → backlog
- 2026-12-09T21:08:18Z quick-white-gannet: changed notes
- 2026-12-09T21:18:19Z quick-white-gannet: changed summary
- 2026-12-09T21:18:19Z quick-white-gannet backlog → dropped
