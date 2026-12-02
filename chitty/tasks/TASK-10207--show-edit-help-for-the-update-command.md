---
title: Show edit help for the update command
status: dropped
created: 2026-12-02
---

## Description

Running chitty update --help reports that update is not a command but does not show the edit options. Showing edit help for this common alias would avoid a second command.

## Notes

### 2026-12-02T15:48:13Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. `COMMAND_HINTS` in `src/chitty/cli.py` maps `update` to `edit`, so `chitty update` now says to use `chitty edit`.

## History

- 2026-12-02T15:48:13Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:13Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:16Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:16Z kind-ebony-gannet backlog → dropped
