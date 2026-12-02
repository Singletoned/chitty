---
title: Make ticket update command discoverable
status: dropped
created: 2026-12-02
---

## Description

During review I tried chitty update --help; the CLI reported that update does not exist and suggested chitty edit. An update alias would avoid this common command-name slip.

## Notes

### 2026-12-02T15:48:19Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. `COMMAND_HINTS` in `src/chitty/cli.py` maps `update` to `edit`, so `chitty update` now says to use `chitty edit`.

## History

- 2026-12-02T15:48:18Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:19Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:19Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:19Z kind-ebony-gannet backlog → dropped
