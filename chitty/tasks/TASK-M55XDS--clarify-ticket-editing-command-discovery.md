---
title: Clarify ticket editing command discovery
status: dropped
created: 2026-12-21
provisional: true
---

## Description

A reviewer tried chitty update --help and received an error directing them to chitty edit; consider exposing update as an alias or improving command discovery.

## Notes

### 2026-12-21T20:41:44Z quick-zinc-ibis

Suggestion origin: plinth

## Summary

Duplicate of TASK-10588. `chitty update` already says to use `chitty edit` (`COMMAND_HINTS` in `src/chitty/cli.py`).

## History

- 2026-12-21T20:41:44Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:44Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:45Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:45Z quick-zinc-ibis backlog → dropped
