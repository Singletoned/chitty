---
title: Clarify ticket editing command discovery
status: dropped
created: 2026-12-02
---

## Description

A reviewer tried chitty update --help to find ticket status options, but the command is named edit. Consider exposing update as a help alias or making edit easier to discover.

## Notes

### 2026-12-02T15:48:31Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

Junk: already fixed. `COMMAND_HINTS` in `src/chitty/cli.py` maps `update` to `edit`, so `chitty update` now says to use `chitty edit`.

## History

- 2026-12-02T15:48:31Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:31Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:22Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:22Z kind-ebony-gannet backlog → dropped
